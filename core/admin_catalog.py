"""Publish and restore complete catalog snapshots for the local panel."""

from collections import defaultdict

from sqlalchemy import select

from core.admin_recipes import RecipeValidationError, check_recipe_catalog
from core.catalog_storage import (
    CatalogNotReady, catalog_payload, get_catalog_publication, lock_working_catalog, record_catalog_version,
)
from core.database import (
    CatalogPublication, CatalogVersion, Client, ClientSku, DietPolicy, Ingredient, Nutrient, Recipe, SessionLocal,
    SkuNutrition, SkuSelectionRule,
)
from core.recommendation_catalog import BRAND_NAME, RecipeCatalog, read_working_catalog
from core.response_renderer import ResponsePayloadError, validate_catalog_text
from core.validation.models import Severity
from core.validation.runner import run_database_validation


class CatalogConflict(ValueError):
    pass


class CatalogValidationError(ValueError):
    def __init__(self, fields, message="Katalog wymaga poprawek przed publikacją."):
        super().__init__(message)
        self.fields = fields


def catalog_history():
    with SessionLocal() as db:
        client_id = db.scalar(select(Client.id).where(Client.name == BRAND_NAME))
        publication = get_catalog_publication(db, client_id) if client_id is not None else None
        if publication is None:
            raise CatalogNotReady
        entries = db.execute(
            select(CatalogVersion.id, CatalogVersion.operation, CatalogVersion.created_at,
                   CatalogVersion.catalog["target_version_id"].as_integer().label("target_version_id"),
                   CatalogPublication.version_id.label("active_version_id"))
            .join(CatalogPublication, CatalogPublication.client_id == CatalogVersion.client_id)
            .where(CatalogVersion.client_id == client_id).order_by(CatalogVersion.id.desc())
        ).all()
        return {
            "active_version_id": entries[0].active_version_id,
            "versions": [
                {"id": row.id, "operation": row.operation, "created_at": row.created_at.isoformat(),
                 "target_version_id": row.target_version_id}
                for row in entries
            ],
        }


def _validate_publication(db, catalog):
    # Reuse the database validator for references, vocabulary and numeric fields.
    report = run_database_validation(db)
    fields = {}
    for issue in report.issues:
        if issue.severity == Severity.ERROR:
            fields[f"{issue.table}.{issue.record_id}.{issue.field}"] = (
                "Pole wymaga poprawy. Szczegóły podaje walidator validate_db.py."
            )
    if fields:
        raise CatalogValidationError(fields)

    for rules in catalog.rules_by_concept.values():
        for rule in rules:
            sku_id = rule["preferred_sku_id"]
            sku = catalog.skus_by_id[sku_id]
            if "nutrition_basis" not in sku:
                fields[f"client_skus.{sku_id}.nutrition_basis"] = "Potwierdź podstawę i postać produktu z reguły doboru."
    for row in catalog.recipes:
        recipe = _recipe_record(row)
        try:
            check_recipe_catalog(recipe, catalog, allow_legacy_volume=True)
        except RecipeValidationError as exc:
            fields.update({f"recipes.{recipe.id}.{key}": message for key, message in exc.fields.items()})
        _check_text(fields, f"recipes.{recipe.id}.title_pl", recipe.title_pl)
        for index, step in enumerate(recipe.steps_pl):
            _check_text(fields, f"recipes.{recipe.id}.steps_pl[{index}]", step)
        for item in recipe.ingredients_data:
            concept = item["concept_id"]
            _check_text(fields, f"ingredients.{concept}.name_pl", catalog.concept_name[concept])
    for sku_id in {rule["preferred_sku_id"] for rules in catalog.rules_by_concept.values() for rule in rules}:
        _check_text(fields, f"client_skus.{sku_id}.name_pl", catalog.sku_name[sku_id])
    if fields:
        raise CatalogValidationError(fields)


def _check_text(fields, key, value):
    try:
        validate_catalog_text(value)
    except ResponsePayloadError:
        fields[key] = "Podaj tekst bez linków."


def _recipe_record(row):
    return Recipe(
        id=row["recipe_id"], title_pl=row["title_pl"], category=row["category"], dish_type=row["dish_type"],
        time_min=row["time_min"], servings=row["servings"], ingredients_data=row["ingredients"], steps_pl=row["steps_pl"],
    )


def publish_catalog():
    with SessionLocal.begin() as db:
        client_id = lock_working_catalog(db)
        catalog = read_working_catalog(db, client_id=client_id)
        _validate_publication(db, catalog)
        version_id = record_catalog_version(db, client_id, "publish", catalog=catalog)
        db.get(CatalogPublication, client_id).version_id = version_id
        return version_id


def undo_catalog_save(version_id=None):
    with SessionLocal.begin() as db:
        client_id = lock_working_catalog(db)
        query = select(CatalogVersion).where(CatalogVersion.client_id == client_id)
        if version_id is None:
            query = query.where(CatalogVersion.operation == "before_save").order_by(CatalogVersion.id.desc()).limit(1)
        else:
            query = query.where(CatalogVersion.id == version_id,
                                CatalogVersion.operation.in_(("before_save", "before_restore")))
        target = db.scalar(query)
        if target is None:
            raise CatalogConflict("Brakuje wskazanej kopii stanu roboczego.")

        current = read_working_catalog(db, client_id=client_id)
        if catalog_payload(current) == target.catalog:
            return target.id
        restored = RecipeCatalog(**target.catalog)
        record_catalog_version(db, client_id, "before_restore", catalog=current)
        _restore_working_catalog(db, client_id, restored)
        return target.id


def rollback_catalog_publication(version_id=None):
    with SessionLocal.begin() as db:
        client_id = lock_working_catalog(db)
        publication = db.get(CatalogPublication, client_id)
        query = select(CatalogVersion.id).where(CatalogVersion.client_id == client_id,
                                                CatalogVersion.operation == "publish",
                                                CatalogVersion.id < publication.version_id)
        if version_id is not None:
            query = query.where(CatalogVersion.id == version_id)
        target_id = db.scalar(query.order_by(CatalogVersion.id.desc()).limit(1))
        if target_id is None:
            raise CatalogConflict("Brakuje wskazanej wcześniejszej publikacji.")
        publication.version_id = target_id
        db.add(CatalogVersion(client_id=client_id, operation="rollback_publication",
                              catalog={"target_version_id": target_id}))
        return target_id


def _restore_working_catalog(db, client_id, catalog):
    ingredients = list(db.scalars(select(Ingredient)))
    _sync_rows(db, ingredients, (Ingredient(id=key, name_pl=name) for key, name in catalog.concept_name.items()),
               key=lambda row: row.id, remove=False)
    db.flush()

    _sync_rows(db, db.scalars(select(Nutrient)),
               (Nutrient(ingredient_id=key, **values) for key, values in catalog.nutrients_by_concept.items()),
               key=lambda row: row.ingredient_id)
    _sync_rows(db, db.scalars(select(DietPolicy)),
               (DietPolicy(ingredient_id=key, **{field: value for field, value in values.items()
                                                if field != "generic_excluded_diets"})
                for key, values in catalog.diet_policy_by_concept.items()), key=lambda row: row.ingredient_id)
    _sync_rows(db, db.scalars(select(Recipe)), map(_recipe_record, catalog.recipes), key=lambda row: row.id)

    products = list(db.scalars(select(ClientSku).where(ClientSku.client_id == client_id)))
    _sync_rows(db, products, (ClientSku(
        id=sku_id, **{column.name: sku[column.name] for column in ClientSku.__table__.columns if column.name != "id"},
    ) for sku_id, sku in catalog.skus_by_id.items()), key=lambda row: row.id, remove=False)
    db.flush()

    metadata = select(SkuNutrition).join(ClientSku).where(ClientSku.client_id == client_id)
    _sync_rows(db, db.scalars(metadata), (
        SkuNutrition(sku_id=sku_id, basis=sku["nutrition_basis"], form=sku["nutrition_form"])
        for sku_id, sku in catalog.skus_by_id.items() if "nutrition_basis" in sku
    ), key=lambda row: row.sku_id)
    current_rules = select(SkuSelectionRule).where(SkuSelectionRule.client_id == client_id)
    _sync_rows(db, db.scalars(current_rules),
               (SkuSelectionRule(**rule) for rules in catalog.rules_by_concept.values() for rule in rules),
               key=lambda row: (row.concept_id, row.condition_type, row.condition_value))
    db.flush()

    for row in products:
        if row.id not in catalog.skus_by_id:
            db.delete(row)
    db.flush()
    for row in ingredients:
        if row.id not in catalog.concept_name:
            db.delete(row)


def _sync_rows(db, current, restored, *, key, remove=True):
    remaining = defaultdict(list)
    for row in current:
        remaining[key(row)].append(row)
    for row in restored:
        matches = remaining[key(row)]
        if not matches:
            db.add(row)
        else:
            previous = matches.pop()
            for column in row.__table__.columns:
                if not column.primary_key:
                    setattr(previous, column.name, getattr(row, column.name))
    if remove:
        for matches in remaining.values():
            for row in matches:
                db.delete(row)
