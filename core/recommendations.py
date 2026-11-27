from __future__ import annotations

import math

from core.recommendation_catalog import CATALOG, RecipeCatalog
from core.recommendation_errors import RecommendationDataError
from core.recommendation_preferences import validate_preference_contract


PREPARED_BROTH_SKUS = frozenset({
    "WINIARY_BULION_DROBIOWY_160G",
    "WINIARY_BULION_WARZYWNY_SLOIK_160G",
})
VOLUME_SKUS = PREPARED_BROTH_SKUS | {
    "WINIARY_MAJONEZ_WEGANSKI_300ML",
    "WINIARY_SOS_CZOSNKOWY_BUTELKA_300ML",
}
SKU_EXCLUDED_DIETS = {
    "WINIARY_BULION_DROBIOWY_160G": {"vegan", "vegetarian", "pescetarian"},
    "WINIARY_SOS_CZOSNKOWY_BUTELKA_300ML": {"vegan"},
    "WINIARY_MAJONEZ_DEKORACYJNY_400ML": {"vegan"},
}


def require_policy(concept_id, catalog, recipe_id=None):
    policy = catalog.diet_policy_by_concept.get(concept_id)
    if policy is None:
        raise RecommendationDataError('missing_policy', recipe_id=recipe_id, concept_id=concept_id)
    return policy


def require_recipe_policies(recipe, catalog):
    # Validate all before any dietary short-circuit can hide a missing record.
    for item in recipe['ingredients']:
        require_policy(item['concept_id'], catalog, recipe.get('recipe_id'))


def catalog_number(value, reason, *, positive=False, **context):
    if isinstance(value, bool):
        raise RecommendationDataError(reason, **context)
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise RecommendationDataError(reason, **context) from None
    if not math.isfinite(number) or (number <= 0 if positive else number < 0):
        raise RecommendationDataError(reason, **context)
    return number


def concept_allows_diet(concept_id: str, diet: str, catalog: RecipeCatalog = CATALOG) -> bool:
    row = require_policy(concept_id, catalog)
    if diet == "none":
        return True

    if diet == "vegetarian":
        return int(row["is_vegetarian_ok"]) == 1
    if diet == "vegan":
        return int(row["is_vegan_ok"]) == 1

    raise ValueError(f"Unknown diet: {diet}")


def concept_allows_restrictions(
    concept_id: str,
    restrictions: list[str],
    catalog: RecipeCatalog = CATALOG,
) -> bool:
    policy = catalog.diet_policy_by_concept.get(concept_id)

    if "gluten_free" in restrictions:
        if policy is None or int(policy.get("is_gluten_free") or 0) != 1:
            return False

    if "lactose_free" in restrictions:
        if policy is None or policy.get("is_lactose_free") != 1:
            return False

    return True


def sku_allows_restrictions(
    sku_id: str,
    restrictions: list[str],
    catalog: RecipeCatalog = CATALOG,
) -> bool:
    sku = catalog.skus_by_id.get(sku_id)

    if "gluten_free" in restrictions:
        if sku is None or int(sku.get("is_gluten_free") or 0) != 1:
            return False

    if "lactose_free" in restrictions:
        if sku is None or sku.get("is_lactose_free") != 1:
            return False

    return True


def recipe_matches_preferences(
    recipe: dict,
    diet: str = "none",
    protein_preference: str = "none",
    restrictions: list[str] | None = None,
    catalog: RecipeCatalog = CATALOG,
    *,
    nutrition_goal: str = "standard",
) -> bool:
    normalized_restrictions = validate_preference_contract(diet, protein_preference, restrictions)
    require_recipe_policies(recipe, catalog)

    if diet == "pescetarian" and any(
        int(catalog.diet_policy_by_concept.get(item["concept_id"], {}).get("is_meat", 0)) == 1
        for item in recipe.get("ingredients", [])
    ):
        return False

    if diet in {"vegetarian", "vegan"} and not all(
        concept_allows_diet(item["concept_id"], diet, catalog=catalog)
        for item in recipe.get("ingredients", [])
    ):
        return False

    if not all(
        concept_allows_restrictions(
            item["concept_id"],
            normalized_restrictions,
            catalog=catalog,
        )
        for item in recipe.get("ingredients", [])
    ):
        return False

    for item in recipe["ingredients"]:
        concept_id = item["concept_id"]
        needs_sku = (diet in catalog.diet_policy_by_concept[concept_id].get("generic_excluded_diets", ())
                     or ("grams" not in item and "sku_ml" in item))
        if needs_sku:
            if choose_sku(concept_id, diet, protein_preference, normalized_restrictions, nutrition_goal, catalog,
                          **ingredient_measures(item)) is None:
                return False

    if protein_preference == "meat":
        return any(
            int(catalog.diet_policy_by_concept.get(item["concept_id"], {}).get("is_meat", 0)) == 1
            for item in recipe.get("ingredients", [])
        )

    if protein_preference == "fish":
        return any(
            int(catalog.diet_policy_by_concept.get(item["concept_id"], {}).get("is_fish", 0)) == 1
            for item in recipe.get("ingredients", [])
        )

    return True


def sku_nutrition_measure(sku_id, sku):
    if "nutrition_basis" in sku:
        return sku["nutrition_basis"], sku["nutrition_form"]
    # Older databases did not store these fields. Use the original reviewed
    # assignments when evaluating their catalogs.
    if sku_id in VOLUME_SKUS:
        return "per_100_ml", "prepared" if sku_id in PREPARED_BROTH_SKUS else "as_sold"
    return "per_100_g", "as_sold"


def ingredient_measures(item):
    return {
        "has_volume": "sku_ml" in item,
        "has_mass": "grams" in item,
        "volume_form": item.get("sku_form", "prepared" if item["concept_id"] == "C007" else "as_sold"),
    }


def choose_sku(
    concept_id: str,
    diet: str,
    protein_preference: str,
    restrictions: list[str] | None,
    nutrition_goal: str,
    catalog: RecipeCatalog = CATALOG,
    *,
    has_volume: bool = True,
    has_mass: bool = True,
    volume_form: str | None = None,
) -> str | None:
    normalized_restrictions = validate_preference_contract(diet, protein_preference, restrictions)

    if concept_id not in catalog.rules_by_concept:
        return None

    for rule in catalog.rules_by_concept[concept_id]:
        condition_type = rule["condition_type"]
        condition_value = str(rule["condition_value"])
        sku_id = rule["preferred_sku_id"]

        rule_matches = (
            (condition_type == "diet" and condition_value == diet)
            or (condition_type == "protein_preference" and condition_value == protein_preference)
            or (condition_type == "restriction" and condition_value in normalized_restrictions)
            or (condition_type == "user_pref" and condition_value in {diet, protein_preference})
            or (condition_type == "nutrition_goal" and condition_value == nutrition_goal)
            or condition_type == "default"
        )
        if not rule_matches:
            continue
        sku = catalog.skus_by_id.get(sku_id)
        if sku is None:
            raise RecommendationDataError('missing_sku', concept_id=concept_id, sku_id=sku_id)
        if sku.get('concept_id') != concept_id:
            raise RecommendationDataError('sku_concept_mismatch', concept_id=concept_id, sku_id=sku_id)
        if 'client_id' in sku and sku['client_id'] != rule.get('client_id'):
            raise RecommendationDataError('sku_client_mismatch', concept_id=concept_id, sku_id=sku_id)
        basis, form = sku_nutrition_measure(sku_id, sku)
        if basis == "per_100_ml":
            if not has_volume:
                # Mass-only recipes keep the original generic fallback.
                return None
            if volume_form is not None and form != volume_form:
                continue
        elif not has_mass or form != "as_sold":
            continue
        if diet in SKU_EXCLUDED_DIETS.get(sku_id, ()):
            continue
        if sku_allows_restrictions(
            sku_id,
            normalized_restrictions,
            catalog=catalog,
        ):
            return sku_id
        if basis == "per_100_ml" and condition_type == "diet":
            # A rejected diet-specific product must not become a default animal-based product.
            return None

    return None


def orchestrate_recipe(
    recipe_id: str,
    diet: str = "none",
    protein_preference: str = "none",
    restrictions: list[str] | None = None,
    nutrition_goal: str = "standard",
    catalog: RecipeCatalog = CATALOG,
) -> dict:
    normalized_restrictions = validate_preference_contract(diet, protein_preference, restrictions)
    recipe = next((item for item in catalog.recipes if item["recipe_id"] == recipe_id), None)
    if recipe is None:
        raise ValueError(f"Recipe not found: {recipe_id}")

    if not recipe_matches_preferences(recipe, diet, protein_preference, normalized_restrictions, catalog,
                                      nutrition_goal=nutrition_goal):
        raise ValueError(f"Recipe {recipe_id} does not satisfy active preferences.")

    total = {"kcal": 0.0, "protein": 0.0, "fat": 0.0, "carbs": 0.0}
    servings = catalog_number(recipe.get('servings'), 'invalid_servings',
                              positive=True, recipe_id=recipe_id)
    brandified_ingredients = []
    used_skus = []
    preparation_steps = []

    for ingredient in recipe["ingredients"]:
        concept_id = ingredient["concept_id"]
        context = dict(recipe_id=recipe_id, concept_id=concept_id)
        grams = None
        if "grams" in ingredient or "sku_ml" not in ingredient:
            grams = catalog_number(ingredient.get('grams'), 'invalid_grams', positive=True, **context)
        ml = None
        if "sku_ml" in ingredient:
            ml = catalog_number(ingredient["sku_ml"], "invalid_volume", positive=True, **context)
        sku_id = None

        # Rules must also be checked when a broken target left no SKU mapping.
        try:
            sku_id = choose_sku(
                concept_id, diet=diet, protein_preference=protein_preference,
                restrictions=normalized_restrictions, nutrition_goal=nutrition_goal,
                catalog=catalog, **ingredient_measures(ingredient),
            )
        except RecommendationDataError as exc:
            exc.recipe_id = recipe_id
            raise

        final_item = {"concept_id": concept_id, "grams": grams}
        amount = grams
        if sku_id is not None:
            sku_row = catalog.skus_by_id[sku_id]
            values = sku_row
            suffix = '100'
            context['sku_id'] = sku_id
            basis, form = sku_nutrition_measure(sku_id, sku_row)
            if basis == "per_100_ml":
                amount = ml
                final_item = {"concept_id": concept_id, "ml": ml}
                if form == "prepared" and concept_id == "C007":
                    preparation_steps.append(
                        f"Przygotuj bulion według instrukcji na opakowaniu i odmierz {ml:g} ml gotowego wywaru."
                    )
                elif form == "prepared":
                    preparation_steps.append(
                        f"Przygotuj produkt według instrukcji na opakowaniu i odmierz {ml:g} ml."
                    )
            final_item["sku_id"] = sku_id
            used_skus.append(sku_id)
        else:
            nutrient = catalog.nutrients_by_concept.get(concept_id)
            if nutrient is None:
                raise RecommendationDataError('missing_nutrients', **context)
            values = nutrient
            suffix = '100g'

        brandified_ingredients.append(final_item)
        multiplier = amount / 100.0
        for label, prefix in [('kcal', 'energy_kcal_'), ('protein', 'protein_g_'),
                              ('fat', 'fat_g_'), ('carbs', 'carbs_g_')]:
            value = catalog_number(values.get(prefix + suffix), 'invalid_' + label, **context)
            total[label] += value * multiplier
            if not math.isfinite(total[label]):
                raise RecommendationDataError('nutrition_overflow', **context)

    per_serving = {key: value / servings for key, value in total.items()}
    if not all(math.isfinite(value) for value in per_serving.values()):
        raise RecommendationDataError('nutrition_overflow', recipe_id=recipe_id)

    return {
        "recipe_id": recipe["recipe_id"],
        "title_pl": recipe["title_pl"],
        "category": recipe["category"],
        "time_min": recipe["time_min"],
        "servings": recipe["servings"],
        "brandified_ingredients": brandified_ingredients,
        "used_skus": sorted(set(used_skus)),
        "nutrition_total": total,
        "nutrition_per_serving": per_serving,
        "steps_pl": preparation_steps + recipe["steps_pl"],
    }


def score_recipe(result: dict, nutrition_goal: str = "standard") -> tuple:
    used = len(result["used_skus"])
    kcal = float(result["nutrition_per_serving"]["kcal"])
    protein = float(result["nutrition_per_serving"]["protein"])
    fat = float(result["nutrition_per_serving"]["fat"])
    carbs = float(result["nutrition_per_serving"]["carbs"])

    if nutrition_goal == "low_kcal":
        return (-kcal, protein, used)
    if nutrition_goal == "high_protein":
        return (protein, -kcal, used)
    if nutrition_goal == "keto":
        return (-carbs, fat, used)

    return (used, -kcal, protein)


def orchestrate_top_n(
    diet: str = "none",
    protein_preference: str = "none",
    restrictions: list[str] | None = None,
    nutrition_goal: str = "standard",
    top_n: int = 3,
    category: str = "kolacja",
    time_max: int | float | None = None,
    catalog: RecipeCatalog = CATALOG,
) -> list[dict]:
    normalized_restrictions = validate_preference_contract(diet, protein_preference, restrictions)
    results = []

    for recipe in catalog.recipes:
        if category and recipe.get("category") != category:
            continue
        if time_max is not None and float(recipe.get("time_min", 9999)) > float(time_max):
            continue
        if not recipe_matches_preferences(
            recipe,
            diet=diet,
            protein_preference=protein_preference,
            restrictions=normalized_restrictions,
            catalog=catalog,
            nutrition_goal=nutrition_goal,
        ):
            continue

        result = orchestrate_recipe(
            recipe["recipe_id"], diet=diet, protein_preference=protein_preference,
            restrictions=normalized_restrictions, nutrition_goal=nutrition_goal, catalog=catalog,
        )
        if nutrition_goal == "keto" and float(result["nutrition_per_serving"]["carbs"]) > 15.0:
            continue
        if "dish_type" not in result:
            result["dish_type"] = recipe.get("dish_type", "unknown")
        results.append(result)

    results.sort(key=lambda item: score_recipe(item, nutrition_goal=nutrition_goal), reverse=True)

    selected = []
    used_types = set()
    for result in results:
        dish_type = result.get("dish_type", "unknown")
        if dish_type in used_types:
            continue
        selected.append(result)
        used_types.add(dish_type)
        if len(selected) >= top_n:
            return selected

    if len(selected) < top_n:
        selected_ids = {item["recipe_id"] for item in selected}
        for result in results:
            if result["recipe_id"] in selected_ids:
                continue
            selected.append(result)
            if len(selected) >= top_n:
                break

    return selected


def get_recommendations(
    diet: str = "none",
    protein_preference: str = "none",
    restrictions: list[str] | None = None,
    nutrition_goal: str = "standard",
    top_n: int = 3,
    category: str = "kolacja",
    time_max: int | None = None,
    catalog: RecipeCatalog = CATALOG,
) -> dict:
    normalized_restrictions = validate_preference_contract(diet, protein_preference, restrictions)
    top_results = orchestrate_top_n(
        diet=diet,
        protein_preference=protein_preference,
        restrictions=normalized_restrictions,
        nutrition_goal=nutrition_goal,
        top_n=top_n,
        category=category,
        time_max=time_max,
        catalog=catalog,
    )
    recommendations = []

    for rank, result in enumerate(top_results, start=1):
        servings = float(result.get("servings", 1))
        used_skus = [
            {"client_sku_id": sku_id, "name_pl": catalog.sku_name.get(sku_id, sku_id)}
            for sku_id in result.get("used_skus", [])
        ]

        ingredients = []
        for ingredient in result.get("brandified_ingredients", []):
            concept_id = ingredient["concept_id"]
            measure = "ml" if "ml" in ingredient else "grams"
            amount = ingredient[measure]
            item = {
                "concept_id": concept_id,
                "name_pl": catalog.concept_name.get(concept_id, concept_id),
                f"{measure}_total": amount,
                f"{measure}_per_serving": amount / servings,
            }
            if "sku_id" in ingredient:
                item["client_sku_id"] = ingredient["sku_id"]
                item["client_sku_name_pl"] = catalog.sku_name.get(ingredient["sku_id"], ingredient["sku_id"])
                if measure == "ml" and concept_id == "C007" and sku_nutrition_measure(
                    ingredient["sku_id"], catalog.skus_by_id[ingredient["sku_id"]]
                )[1] == "prepared":
                    item["name_pl"] = "gotowy wywar po przygotowaniu"
            ingredients.append(item)

        recommendations.append(
            {
                "rank": rank,
                "recipe_id": result["recipe_id"],
                "title_pl": result["title_pl"],
                "category": result.get("category", category),
                "dish_type": result.get("dish_type", "unknown"),
                "time_min": result.get("time_min"),
                "servings": result.get("servings"),
                "nutrition_per_serving": result.get("nutrition_per_serving"),
                "nutrition_total": result.get("nutrition_total"),
                "used_skus": used_skus,
                "ingredients": ingredients,
                "steps_pl": result.get("steps_pl", []),
            }
        )

    return {
        "query": {
            "diet": diet,
            "protein_preference": protein_preference,
            "restrictions": normalized_restrictions,
            "nutrition_goal": nutrition_goal,
            "category": category,
            "time_max": time_max,
            "top_n": top_n,
        },
        "recommendations": recommendations,
    }
