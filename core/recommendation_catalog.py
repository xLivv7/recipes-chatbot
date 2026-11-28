from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import inspect, select

from core.catalog_brand import BRAND_NAME, DEFAULT_BRAND_SLUG, has_column, recipes_for_client, resolve_brand
from core.database import (CatalogPublication, CatalogVersion, Client, ClientSku, DietPolicy,
                           Ingredient, Nutrient, SessionLocal, SkuNutrition, SkuSelectionRule)


class PublicationNotFound(RuntimeError):
    pass


# The reviewed generic garlic sauce contains dairy and the generic broth contains meat.
# These restrictions apply when a recipe uses the generic ingredient (DEC-04).
GENERIC_DIET_EXCLUSIONS = {
    "C004": frozenset({"vegan"}),
    "C007": frozenset({"vegetarian", "vegan", "pescetarian"}),
}


@dataclass(frozen=True)
class RecipeCatalog:
    recipes: list[dict]
    diet_policy_by_concept: dict[str, dict]
    nutrients_by_concept: dict[str, dict]
    skus_by_id: dict[str, dict]
    sku_name: dict[str, str]
    concept_to_skus: dict[str, list[str]]
    rules_by_concept: dict[str, list[dict]]
    concept_name: dict[str, str]


def read_working_catalog(db, *, client_id=None) -> RecipeCatalog:
    if client_id is None:
        client_id = resolve_brand(db, DEFAULT_BRAND_SLUG).client_id
    recipe_query = recipes_for_client(db, client_id)
    recipes = [
        {
            "recipe_id": recipe.id,
            "title_pl": recipe.title_pl,
            "category": recipe.category,
            "dish_type": recipe.dish_type,
            "time_min": recipe.time_min,
            "servings": recipe.servings,
            "ingredients": recipe.ingredients_data,
            "steps_pl": recipe.steps_pl,
        }
        for recipe in db.scalars(recipe_query)
    ]

    diet_policy_by_concept = {
        policy.ingredient_id: {
            "is_vegetarian_ok": policy.is_vegetarian_ok,
            "is_vegan_ok": policy.is_vegan_ok,
            "is_meat": policy.is_meat,
            "is_fish": policy.is_fish,
            "is_keto_ok": policy.is_keto_ok,
            "is_gluten_free": policy.is_gluten_free,
            "is_lactose_free": policy.is_lactose_free,
            "generic_excluded_diets": GENERIC_DIET_EXCLUSIONS.get(policy.ingredient_id, ()),
        }
        for policy in db.query(DietPolicy).all()
    }

    nutrients_by_concept = {
        nutrient.ingredient_id: {
            "energy_kcal_100g": nutrient.energy_kcal_100g,
            "protein_g_100g": nutrient.protein_g_100g,
            "fat_g_100g": nutrient.fat_g_100g,
            "carbs_g_100g": nutrient.carbs_g_100g,
        }
        for nutrient in db.query(Nutrient).all()
    }

    skus_by_id: dict[str, dict] = {}
    sku_name: dict[str, str] = {}
    concept_to_skus: dict[str, list[str]] = {}

    skus = db.query(ClientSku).filter(ClientSku.client_id == client_id)
    rules = db.query(SkuSelectionRule).filter(SkuSelectionRule.client_id == client_id)

    basis_for_sku = {}
    if inspect(db.connection()).has_table(SkuNutrition.__tablename__):
        sku_nutrition = select(SkuNutrition).join(ClientSku).where(ClientSku.client_id == client_id)
        basis_for_sku = {row.sku_id: row for row in db.scalars(sku_nutrition)}

    for sku in skus.all():
        skus_by_id[sku.id] = {
            "client_sku_id": sku.id,
            "client_id": sku.client_id,
            "name_pl": sku.name_pl,
            "energy_kcal_100": sku.energy_kcal_100,
            "protein_g_100": sku.protein_g_100,
            "fat_g_100": sku.fat_g_100,
            "carbs_g_100": sku.carbs_g_100,
            "is_gluten_free": sku.is_gluten_free,
            "is_lactose_free": sku.is_lactose_free,
            "concept_id": sku.concept_id,
        }
        if sku.id in basis_for_sku:
            metadata = basis_for_sku[sku.id]
            skus_by_id[sku.id].update(nutrition_basis=metadata.basis, nutrition_form=metadata.form)
        sku_name[sku.id] = sku.name_pl
        if sku.concept_id:
            concept_to_skus.setdefault(sku.concept_id, []).append(sku.id)

    rules_by_concept: dict[str, list[dict]] = {}
    for rule in rules.order_by(SkuSelectionRule.rule_order).all():
        rules_by_concept.setdefault(rule.concept_id, []).append(
            {
                "client_id": rule.client_id,
                "concept_id": rule.concept_id,
                "rule_order": rule.rule_order,
                "condition_type": rule.condition_type,
                "condition_value": rule.condition_value,
                "preferred_sku_id": rule.preferred_sku_id,
            }
        )

    concept_name = {ingredient.id: ingredient.name_pl for ingredient in db.query(Ingredient).all()}

    return RecipeCatalog(
        recipes=recipes,
        diet_policy_by_concept=diet_policy_by_concept,
        nutrients_by_concept=nutrients_by_concept,
        skus_by_id=skus_by_id,
        sku_name=sku_name,
        concept_to_skus=concept_to_skus,
        rules_by_concept=rules_by_concept,
        concept_name=concept_name,
    )


def load_recipe_catalog() -> RecipeCatalog:
    """Read the working copy for catalog checks and legacy callers."""
    db = SessionLocal()
    try:
        return read_working_catalog(db)
    finally:
        db.close()


def _read_active_publication(db, client_id):
    publication = (
        select(CatalogVersion.id, CatalogVersion.catalog)
        .join(CatalogPublication, CatalogPublication.version_id == CatalogVersion.id)
        .where(CatalogPublication.client_id == client_id, CatalogVersion.client_id == client_id)
    )
    row = db.execute(publication).one_or_none()
    if row is None:
        raise PublicationNotFound("Brak aktywnej publikacji katalogu.")
    return row.id, RecipeCatalog(**row.catalog)


def _load_initial_catalog() -> RecipeCatalog:
    with SessionLocal() as db:
        if not inspect(db.connection()).has_table(CatalogPublication.__tablename__):
            return read_working_catalog(db)
        brand = resolve_brand(db, DEFAULT_BRAND_SLUG)
        try:
            return _read_active_publication(db, brand.client_id)[1]
        except PublicationNotFound:
            return read_working_catalog(db, client_id=brand.client_id)


def load_active_publication(brand=None):
    """Read the pointer and its immutable catalog in the same SQL statement."""
    with SessionLocal() as db:
        if not inspect(db.connection()).has_table(CatalogPublication.__tablename__):
            if brand is None and not has_column(db, Client, "slug"):
                return None, CATALOG
            raise PublicationNotFound
        brand = brand or resolve_brand(db, DEFAULT_BRAND_SLUG)
        return _read_active_publication(db, brand.client_id)


CATALOG = _load_initial_catalog()
