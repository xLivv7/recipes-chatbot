"""Validate, preview and save recipes in the working catalog."""

from itertools import product
import re

from sqlalchemy import Integer, column, func, select, true
from sqlalchemy.dialects.postgresql import JSONB

from core.catalog_storage import CatalogNotReady, get_catalog_publication, lock_working_catalog, record_catalog_version
from core.database import CatalogVersion, Client, Ingredient, Recipe, SessionLocal
from core.recommendation_catalog import BRAND_NAME, read_working_catalog
from core.recommendation_preferences import validate_preference_contract
from core.recommendations import choose_sku, ingredient_measures, recipe_matches_preferences, sku_nutrition_measure
from core.recommendation_errors import RecommendationDataError
from core.response_renderer import ResponsePayloadError, validate_catalog_text
from core.validation.constants import (
    DIETS, MEAL_CATEGORIES, NUTRIENT_FIELDS, NUTRITION_GOALS, PROTEIN_PREFERENCES, RECIPE_ID_PATTERN,
    SKU_NUTRIENT_FIELDS, SUPPORTED_RESTRICTIONS,
)
from core.validation.helpers import is_number


RECIPE_INPUT_FIELDS = {"title_pl", "category", "dish_type", "time_min", "servings", "ingredients_data", "steps_pl"}
INGREDIENT_INPUT_FIELDS = {"concept_id", "grams", "sku_ml", "sku_form"}
SKU_FORMS = ("as_sold", "prepared")


class RecipeValidationError(ValueError):
    def __init__(self, fields):
        super().__init__("Popraw dane przepisu.")
        self.fields = fields


class RecipeNotFound(LookupError):
    pass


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


def _check_ingredient(item, field, errors, *, legacy_volume=False):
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
    if "sku_ml" in item and item.get("sku_form") not in SKU_FORMS and not legacy_volume:
        errors[f"{field}.sku_form"] = "Wybierz postać produktu dla ilości w ml."
    if "sku_ml" not in item and "sku_form" in item:
        errors[f"{field}.sku_form"] = "Postać dotyczy wariantu w ml."


def _parse_recipe(data, *, legacy_ingredients=()):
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
        remaining_legacy = list(legacy_ingredients)
        for index, item in enumerate(ingredients):
            legacy_volume = item in remaining_legacy
            if legacy_volume:
                remaining_legacy.remove(item)
            _check_ingredient(item, f"ingredients_data[{index}]", errors, legacy_volume=legacy_volume)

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


def _find_unusable_volumes(recipe, catalog, required):
    restrictions = [(), *((item,) for item in sorted(SUPPORTED_RESTRICTIONS)), tuple(sorted(SUPPORTED_RESTRICTIONS))]
    for diet, protein in product(sorted(DIETS), sorted(PROTEIN_PREFERENCES)):
        try:
            validate_preference_contract(diet, protein, ())
        except ValueError:
            continue
        for restriction, goal in product(restrictions, sorted(NUTRITION_GOALS)):
            if not recipe_matches_preferences(recipe, diet, protein, restriction, catalog, nutrition_goal=goal):
                continue
            for index in list(required):
                item = recipe["ingredients"][index]
                sku_id = choose_sku(item["concept_id"], diet, protein, restriction, goal, catalog,
                                    **ingredient_measures(item))
                if sku_id is not None:
                    sku = catalog.skus_by_id[sku_id]
                    basis, form = sku_nutrition_measure(sku_id, sku)
                    if (basis, form) == ("per_100_ml", item["sku_form"]) and _has_nutrients(sku, SKU_NUTRIENT_FIELDS):
                        required.remove(index)
            if not required:
                return required
    return required


def check_recipe_catalog(recipe, catalog, *, allow_legacy_volume=False):
    errors = {}
    required_volumes = set()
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
        has_volume_to_check = "sku_ml" in item and ("sku_form" in item or not allow_legacy_volume)
        if has_volume_to_check:
            required_volumes.add(index)
    if not errors and required_volumes:
        try:
            missing = _find_unusable_volumes(
                {"recipe_id": recipe.id, "ingredients": recipe.ingredients_data}, catalog, required_volumes,
            )
        except RecommendationDataError:
            errors["ingredients_data"] = "Sprawdź reguły doboru produktów dla składników."
        else:
            for index in sorted(missing):
                errors[f"ingredients_data[{index}].sku_ml"] = "Reguły doboru nie wskazują produktu na 100 ml w tej postaci."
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


def _get_recipe(db, recipe_id):
    recipe = db.get(Recipe, recipe_id)
    if recipe is None:
        raise RecipeNotFound
    return recipe


def _parse_recipe_update(current, changes):
    if not isinstance(changes, dict) or not changes or changes.keys() - RECIPE_INPUT_FIELDS:
        raise RecipeValidationError({"form": "Sprawdź pola formularza przepisu."})
    fields = {field: getattr(current, field) for field in RECIPE_INPUT_FIELDS}
    # Imported recipes can carry a reviewed ml variant without an explicit form.
    legacy = [
        item for item in (current.ingredients_data or ())
        if isinstance(item, dict) and "sku_ml" in item and "sku_form" not in item
    ]
    recipe = _parse_recipe(fields | changes, legacy_ingredients=legacy)
    recipe.id = current.id
    return recipe


def preview_recipe(data, recipe_id=None):
    recipe = _parse_recipe(data) if recipe_id is None else None
    with SessionLocal() as db:
        client_id = db.scalar(select(Client.id).where(Client.name == BRAND_NAME))
        if client_id is None or get_catalog_publication(db, client_id) is None:
            raise CatalogNotReady
        if recipe_id is not None:
            recipe = _parse_recipe_update(_get_recipe(db, recipe_id), data)
        catalog = read_working_catalog(db, client_id=client_id)
        check_recipe_catalog(recipe, catalog, allow_legacy_volume=recipe_id is not None)
        return _recipe_card(recipe, catalog.concept_name)


def add_recipe(data):
    recipe = _parse_recipe(data)
    with SessionLocal.begin() as db:
        client_id = lock_working_catalog(db)
        catalog = read_working_catalog(db, client_id=client_id)
        check_recipe_catalog(recipe, catalog)
        highest_id = max((int(row["recipe_id"][1:]) for row in catalog.recipes
                          if re.fullmatch(RECIPE_ID_PATTERN, row["recipe_id"])), default=0)
        # A restore can remove a recipe from the working list while its ID
        # still identifies that recipe in an existing snapshot.
        history_rows = func.jsonb_array_elements(CatalogVersion.catalog["recipes"]).table_valued(
            column("value", JSONB),
        )
        previous_id = history_rows.c.value["recipe_id"].astext
        historical_max = db.scalar(
            select(func.max(func.substr(previous_id, 2).cast(Integer)))
            .select_from(CatalogVersion).join(history_rows, true())
            .where(CatalogVersion.client_id == client_id, previous_id.op("~")(RECIPE_ID_PATTERN))
        )
        highest_id = max(highest_id, historical_max or 0)
        recipe.id = f"R{highest_id + 1:03d}"
        record_catalog_version(db, client_id, "before_save", catalog=catalog)
        db.add(recipe)
        return recipe.id


def update_recipe(recipe_id, data):
    with SessionLocal.begin() as db:
        client_id = lock_working_catalog(db)
        current = _get_recipe(db, recipe_id)
        recipe = _parse_recipe_update(current, data)
        changed = {field: getattr(recipe, field) for field in data
                   if getattr(current, field) != getattr(recipe, field)}
        if changed:
            catalog = read_working_catalog(db, client_id=client_id)
            check_recipe_catalog(recipe, catalog, allow_legacy_volume=True)
            record_catalog_version(db, client_id, "before_save", catalog=catalog)
            for field, value in changed.items():
                setattr(current, field, value)
        return recipe_id


def delete_recipe(recipe_id):
    with SessionLocal.begin() as db:
        client_id = lock_working_catalog(db)
        recipe = _get_recipe(db, recipe_id)
        record_catalog_version(db, client_id, "before_save")
        db.delete(recipe)
    return recipe_id
