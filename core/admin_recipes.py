"""Validate, preview and save recipes in the working catalog."""

import re

from sqlalchemy import select

from core.catalog_storage import CatalogNotReady, get_catalog_publication, lock_working_catalog, record_catalog_version
from core.database import Client, Ingredient, Recipe, SessionLocal
from core.recommendation_catalog import BRAND_NAME, read_working_catalog
from core.recommendations import SKU_EXCLUDED_DIETS, concept_allows_diet, concept_allows_restrictions
from core.response_renderer import ResponsePayloadError, validate_catalog_text
from core.validation.constants import (
    DIETS, MEAL_CATEGORIES, NUTRIENT_FIELDS, NUTRITION_GOALS, PROTEIN_PREFERENCES, RECIPE_ID_PATTERN,
    SKU_NUTRIENT_FIELDS, SUPPORTED_RESTRICTIONS,
)
from core.validation.helpers import is_number


RECIPE_INPUT_FIELDS = {"title_pl", "category", "dish_type", "time_min", "servings", "ingredients_data", "steps_pl"}
INGREDIENT_INPUT_FIELDS = {"concept_id", "grams", "sku_ml", "sku_form"}
SKU_FORMS = ("as_sold", "prepared")
RULE_VALUES = {
    "default": {"any"},
    "diet": DIETS,
    "protein_preference": PROTEIN_PREFERENCES,
    "user_pref": DIETS | PROTEIN_PREFERENCES,
    "nutrition_goal": NUTRITION_GOALS,
    "restriction": SUPPORTED_RESTRICTIONS,
}


class RecipeValidationError(ValueError):
    def __init__(self, fields):
        super().__init__("Popraw dane przepisu.")
        self.fields = fields


def _valid_text(value):
    try:
        validate_catalog_text(value)
        value.encode("utf-8")
    except (ResponsePayloadError, UnicodeError):
        return False
    return "\x00" not in value


def _positive(value):
    try:
        return is_number(value) and value > 0
    except OverflowError:
        return False


def _check_ingredient(item, field, errors):
    if not isinstance(item, dict) or item.keys() - INGREDIENT_INPUT_FIELDS:
        errors[field] = "Sprawdź pola składnika."
        return
    concept = item.get("concept_id")
    if not _valid_text(concept):
        errors[f"{field}.concept_id"] = "Wybierz koncept składnika z podpowiedzi."
    if not item.keys() & {"grams", "sku_ml"}:
        errors[f"{field}.grams"] = "Podaj ilość w gramach lub mililitrach."
    for amount, unit in (("grams", "g"), ("sku_ml", "ml")):
        if amount in item and not _positive(item[amount]):
            errors[f"{field}.{amount}"] = f"Podaj dodatnią ilość w {unit}."
    if "sku_ml" in item and item.get("sku_form") not in SKU_FORMS:
        errors[f"{field}.sku_form"] = "Wybierz postać produktu dla ilości w ml."
    if "sku_ml" not in item and "sku_form" in item:
        errors[f"{field}.sku_form"] = "Postać dotyczy wariantu w ml."


def _parse_recipe(data):
    if not isinstance(data, dict) or data.keys() - RECIPE_INPUT_FIELDS:
        raise RecipeValidationError({"form": "Sprawdź pola formularza przepisu."})

    errors = {}
    for field, message in (
        ("title_pl", "Podaj nazwę przepisu bez linków."),
        ("dish_type", "Podaj typ dania, np. zupa."),
    ):
        if not _valid_text(data.get(field)):
            errors[field] = message
    category = data.get("category")
    if not isinstance(category, str) or category not in MEAL_CATEGORIES:
        errors["category"] = "Wybierz kategorię posiłku."
    minutes = data.get("time_min")
    if type(minutes) is not int or not 0 < minutes <= 2_147_483_647:
        errors["time_min"] = "Podaj czas w pełnych minutach większy od zera."
    if not _positive(data.get("servings")):
        errors["servings"] = "Podaj liczbę porcji większą od zera."

    ingredients = data.get("ingredients_data")
    if not isinstance(ingredients, list) or not ingredients:
        errors["ingredients_data"] = "Dodaj co najmniej jeden składnik."
    else:
        for index, item in enumerate(ingredients):
            _check_ingredient(item, f"ingredients_data[{index}]", errors)

    steps = data.get("steps_pl")
    if not isinstance(steps, list) or not steps:
        errors["steps_pl"] = "Dodaj co najmniej jeden krok."
    else:
        for index, step in enumerate(steps):
            if not _valid_text(step):
                errors[f"steps_pl[{index}]"] = "Napisz krok przygotowania bez linków."
    if errors:
        raise RecipeValidationError(errors)

    return Recipe(
        title_pl=data["title_pl"].strip(), category=category, dish_type=data["dish_type"].strip(),
        time_min=minutes, servings=float(data["servings"]),
        ingredients_data=[dict(item, concept_id=item["concept_id"].strip()) for item in ingredients],
        steps_pl=[step.strip() for step in steps],
    )


def _has_nutrients(values, columns):
    return values is not None and all(is_number(values.get(key)) and values[key] >= 0 for key in columns)


def _rule_can_apply(condition, value, sku_id, concepts, catalog):
    if value not in RULE_VALUES.get(condition, ()):
        return False
    if condition in ("diet", "user_pref") and value in DIETS:
        if value in SKU_EXCLUDED_DIETS.get(sku_id, ()):
            return False
        if value in ("vegan", "vegetarian"):
            return all(concept_allows_diet(concept, value, catalog) for concept in concepts)
        if value == "pescetarian":
            return all(catalog.diet_policy_by_concept[concept].get("is_meat") != 1 for concept in concepts)
    if condition in ("protein_preference", "user_pref") and value in ("meat", "fish"):
        return any(catalog.diet_policy_by_concept[concept].get(f"is_{value}") == 1 for concept in concepts)
    if condition == "restriction":
        return all(concept_allows_restrictions(concept, [value], catalog) for concept in concepts)
    return True


def _has_volume_source(catalog, item, concepts):
    concept = item["concept_id"]
    for rule in catalog.rules_by_concept.get(concept, ()):
        sku_id = rule["preferred_sku_id"]
        sku = catalog.skus_by_id.get(sku_id)
        condition = rule["condition_type"]
        value = rule["condition_value"]
        if (sku is None or sku["concept_id"] != concept or sku["client_id"] != rule["client_id"]
                or sku.get("nutrition_basis") != "per_100_ml" or sku.get("nutrition_form") != item["sku_form"]):
            continue
        if not _rule_can_apply(condition, value, sku_id, concepts, catalog):
            continue
        if condition == "restriction" and sku.get(f"is_{value}") != 1:
            continue
        if _has_nutrients(sku, SKU_NUTRIENT_FIELDS):
            return True
    return False


def _check_catalog(recipe, catalog):
    errors = {}
    concepts_with_policies = [item["concept_id"] for item in recipe.ingredients_data
                              if item["concept_id"] in catalog.diet_policy_by_concept]
    for index, item in enumerate(recipe.ingredients_data):
        field = f"ingredients_data[{index}]"
        concept = item["concept_id"]
        if concept not in catalog.concept_name:
            errors[f"{field}.concept_id"] = "Wybrany koncept nie istnieje."
            continue
        if concept not in catalog.diet_policy_by_concept:
            errors[f"{field}.concept_id"] = "Składnik nie ma polityki dietetycznej."
        if "grams" in item and not _has_nutrients(catalog.nutrients_by_concept.get(concept), NUTRIENT_FIELDS):
            errors[f"{field}.grams"] = "Brakuje wartości odżywczych dla wariantu w gramach."
        if "sku_ml" in item and not _has_volume_source(catalog, item, concepts_with_policies):
            errors[f"{field}.sku_ml"] = "Reguły doboru nie wskazują produktu na 100 ml w tej postaci."
    if errors:
        raise RecipeValidationError(errors)


def _recipe_summary(recipe):
    return {"recipe_id": recipe.id, "title_pl": recipe.title_pl, "category": recipe.category,
            "time_min": recipe.time_min, "servings": recipe.servings}


def _recipe_card(recipe, names):
    ingredients = [
        {**item, "name_pl": names.get(item["concept_id"], item["concept_id"])}
        for item in recipe.ingredients_data
    ]
    return {**_recipe_summary(recipe), "dish_type": recipe.dish_type,
            "ingredients_data": ingredients, "steps_pl": recipe.steps_pl}


def list_recipes():
    with SessionLocal() as db:
        client_id = db.scalar(select(Client.id).where(Client.name == BRAND_NAME))
        recipes = db.scalars(select(Recipe).order_by(Recipe.id))
        return {"recipes": [_recipe_summary(recipe) for recipe in recipes],
                "writes_enabled": client_id is not None and get_catalog_publication(db, client_id) is not None}


def get_recipe_card(recipe_id):
    with SessionLocal() as db:
        recipe = db.get(Recipe, recipe_id)
        if recipe is not None:
            ids = {item["concept_id"] for item in recipe.ingredients_data}
            names = dict(db.execute(select(Ingredient.id, Ingredient.name_pl).where(Ingredient.id.in_(ids))).all())
            return _recipe_card(recipe, names)
    return None


def preview_recipe(data):
    recipe = _parse_recipe(data)
    with SessionLocal() as db:
        client_id = db.scalar(select(Client.id).where(Client.name == BRAND_NAME))
        if client_id is None or get_catalog_publication(db, client_id) is None:
            raise CatalogNotReady
        catalog = read_working_catalog(db, client_id=client_id)
        _check_catalog(recipe, catalog)
        return _recipe_card(recipe, catalog.concept_name)


def add_recipe(data):
    recipe = _parse_recipe(data)
    with SessionLocal.begin() as db:
        client_id = lock_working_catalog(db)
        catalog = read_working_catalog(db, client_id=client_id)
        _check_catalog(recipe, catalog)
        highest_id = max((int(row["recipe_id"][1:]) for row in catalog.recipes
                          if re.fullmatch(RECIPE_ID_PATTERN, row["recipe_id"])), default=0)
        recipe.id = f"R{highest_id + 1:03d}"
        record_catalog_version(db, client_id, "before_save", catalog=catalog)
        db.add(recipe)
        return recipe.id
