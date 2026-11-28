"""Read and write the local brand's working products."""

import math
import unicodedata

from sqlalchemy import select

from core.catalog_brand import DEFAULT_BRAND_SLUG, resolve_brand
from core.catalog_storage import (
    LEGACY_NUTRITION, get_catalog_publication, lock_working_catalog, record_catalog_version,
)
from core.database import (
    ADMIN_SKU_SEQUENCE, ClientSku, Ingredient, SessionLocal, SkuNutrition, SkuSelectionRule,
)


NUTRIENT_COLUMNS = {
    "kcal": "energy_kcal_100",
    "protein": "protein_g_100",
    "fat": "fat_g_100",
    "carbs": "carbs_g_100",
}
PRODUCT_FIELDS = {
    "name_pl", "concept_id", "nutrition_basis", "nutrition_form", "nutrition_per_100",
    "is_gluten_free", "is_lactose_free",
}


class ProductValidationError(ValueError):
    def __init__(self, fields):
        super().__init__("Popraw dane produktu.")
        self.fields = fields


class ProductNotFound(LookupError):
    pass


class ProductInUse(ValueError):
    pass


def _product_fields(data, *, partial=False):
    if not isinstance(data, dict) or not data or data.keys() - PRODUCT_FIELDS:
        raise ProductValidationError({"form": "Sprawdź pola formularza produktu."})

    required = data.keys() if partial else PRODUCT_FIELDS
    errors = {}
    fields = {}
    for field, message in (("name_pl", "Podaj nazwę produktu."), ("concept_id", "Wybierz koncept z listy.")):
        if field not in required:
            continue
        value = data.get(field)
        if (not isinstance(value, str) or not value.strip() or "\x00" in value
                or any(0xD800 <= ord(char) <= 0xDFFF for char in value)):
            errors[field] = message
        else:
            fields[field] = value.strip()
    for field, choices, message in (
        ("nutrition_basis", ("per_100_g", "per_100_ml"), "Wybierz 100 g albo 100 ml."),
        ("nutrition_form", ("as_sold", "prepared"), "Wybierz postać, której dotyczą wartości."),
    ):
        if field in required and data.get(field) not in choices:
            errors[field] = message

    gluten = data.get("is_gluten_free")
    lactose = data.get("is_lactose_free")
    if "is_gluten_free" in required:
        if type(gluten) is not int or gluten not in (0, 1):
            errors["is_gluten_free"] = "Wskaż, czy produkt jest dopuszczony jako bezglutenowy."
        else:
            fields["is_gluten_free"] = gluten
    if "is_lactose_free" in required:
        if "is_lactose_free" not in data or (lactose is not None and (type(lactose) is not int or lactose not in (0, 1))):
            errors["is_lactose_free"] = "Wybierz status laktozy."
        else:
            fields["is_lactose_free"] = lactose

    if "nutrition_per_100" in required:
        _read_nutrients(data.get("nutrition_per_100"), partial, fields, errors)
    if errors:
        raise ProductValidationError(errors)
    return fields


def _read_nutrients(nutrition, partial, fields, errors):
    if not isinstance(nutrition, dict) or not nutrition or nutrition.keys() - NUTRIENT_COLUMNS.keys():
        errors["nutrition_per_100"] = "Podaj właściwe wartości odżywcze."
        return
    for label in nutrition if partial else NUTRIENT_COLUMNS:
        value = nutrition.get(label)
        try:
            valid = type(value) in (int, float) and math.isfinite(value) and value >= 0
        except OverflowError:
            valid = False
        if valid:
            fields[NUTRIENT_COLUMNS[label]] = value
        else:
            errors[f"nutrition_per_100.{label}"] = "Wpisz liczbę większą lub równą zero."


def _search_key(value):
    folded = value.casefold().replace("ł", "l")
    return "".join(char for char in unicodedata.normalize("NFKD", folded) if not unicodedata.combining(char))


def suggest_concepts(query):
    query = _search_key(query.strip())
    if not query:
        return []
    terms = query.split()
    # The working concept dictionary is small and the same normalization applies to both sides.
    with SessionLocal() as db:
        concepts = db.execute(select(Ingredient.id, Ingredient.name_pl)).all()
    matches = []
    for concept_id, name in concepts:
        key = _search_key(name)
        if all(term in key for term in terms):
            matches.append((key != query, not key.startswith(query), key, concept_id, name))
    return [{"id": concept_id, "name_pl": name} for *_, concept_id, name in sorted(matches)[:12]]


def list_products(*, brand_slug=DEFAULT_BRAND_SLUG):
    with SessionLocal() as db:
        client_id = resolve_brand(db, brand_slug).client_id
        publication = get_catalog_publication(db, client_id)
        rows = (
            select(ClientSku, Ingredient.name_pl)
            .outerjoin(Ingredient, Ingredient.id == ClientSku.concept_id)
            .where(ClientSku.client_id == client_id)
            .order_by(ClientSku.name_pl, ClientSku.id)
        )
        if publication is not None:
            rows = rows.add_columns(SkuNutrition).outerjoin(SkuNutrition, SkuNutrition.sku_id == ClientSku.id)
        products = []
        for sku, concept_name, *metadata in db.execute(rows):
            if publication is not None:
                info = metadata[0]
                basis, form = (info.basis, info.form) if info else (None, None)
            else:
                basis, form = LEGACY_NUTRITION.get(sku.id, (None, None))
            products.append({
                "id": sku.id, "name_pl": sku.name_pl, "concept_id": sku.concept_id, "concept_name": concept_name,
                "nutrition_basis": basis, "nutrition_form": form,
                "nutrition_per_100": {label: getattr(sku, column) for label, column in NUTRIENT_COLUMNS.items()},
                "is_gluten_free": sku.is_gluten_free, "is_lactose_free": sku.is_lactose_free,
            })
        return {"products": products, "writes_enabled": publication is not None}


def add_product(data, *, brand_slug=DEFAULT_BRAND_SLUG):
    fields = _product_fields(data)
    with SessionLocal.begin() as db:
        client_id = lock_working_catalog(db, brand_slug)
        _check_concept(db, fields["concept_id"])
        record_catalog_version(db, client_id, "before_save")
        while True:
            sku_id = f"SKU-{db.scalar(select(ADMIN_SKU_SEQUENCE.next_value())):06d}"
            if db.get(ClientSku, sku_id) is None:
                break
        db.add(ClientSku(id=sku_id, client_id=client_id, **fields))
        db.flush()
        db.add(SkuNutrition(sku_id=sku_id, basis=data["nutrition_basis"], form=data["nutrition_form"]))
        return sku_id


def _check_concept(db, concept_id):
    if db.get(Ingredient, concept_id) is None:
        raise ProductValidationError({"concept_id": "Wybrany koncept nie istnieje. Wybierz go ponownie."})


def _get_product(db, client_id, sku_id):
    sku = db.get(ClientSku, sku_id)
    if sku is None or sku.client_id != client_id:
        raise ProductNotFound
    return sku


def update_product(sku_id, data, *, brand_slug=DEFAULT_BRAND_SLUG):
    fields = _product_fields(data, partial=True)
    with SessionLocal.begin() as db:
        client_id = lock_working_catalog(db, brand_slug)
        sku = _get_product(db, client_id, sku_id)
        changes = {field: value for field, value in fields.items() if getattr(sku, field) != value}
        if "concept_id" in changes:
            _check_concept(db, changes["concept_id"])
        _check_product_rules(db, sku, changes)

        metadata = db.get(SkuNutrition, sku.id)
        old_basis = metadata.basis if metadata else None
        old_form = metadata.form if metadata else None
        basis = data.get("nutrition_basis", old_basis)
        form = data.get("nutrition_form", old_form)
        metadata_changed = (basis, form) != (old_basis, old_form)
        if metadata_changed and (basis is None or form is None):
            field = "nutrition_basis" if basis is None else "nutrition_form"
            raise ProductValidationError({field: "Uzupełnij jednostkę i postać produktu razem."})
        if not changes and not metadata_changed:
            return sku_id

        record_catalog_version(db, client_id, "before_save")
        for field, value in changes.items():
            setattr(sku, field, value)
        if metadata_changed:
            if metadata is None:
                db.add(SkuNutrition(sku_id=sku_id, basis=basis, form=form))
            else:
                metadata.basis = basis
                metadata.form = form
        return sku_id


def delete_product(sku_id, *, brand_slug=DEFAULT_BRAND_SLUG):
    with SessionLocal.begin() as db:
        client_id = lock_working_catalog(db, brand_slug)
        sku = _get_product(db, client_id, sku_id)
        rule = select(SkuSelectionRule.id).where(SkuSelectionRule.preferred_sku_id == sku_id).limit(1)
        if db.scalar(rule) is not None:
            raise ProductInUse("Ten produkt jest używany przez regułę doboru. Najpierw zmień przypisanie w regule.")
        record_catalog_version(db, client_id, "before_save")
        db.delete(sku)
    return sku_id


def _check_product_rules(db, sku, changes):
    diet_fields = {"gluten_free": "is_gluten_free", "lactose_free": "is_lactose_free"}
    if not changes.keys() & {"concept_id", *diet_fields.values()}:
        return
    rules = select(SkuSelectionRule).where(SkuSelectionRule.preferred_sku_id == sku.id)
    errors = {}
    for rule in db.scalars(rules):
        if "concept_id" in changes and rule.concept_id != changes["concept_id"]:
            errors["concept_id"] = "Z tym produktem jest powiązana reguła doboru dla obecnego konceptu."
        if rule.condition_type == "restriction":
            field = diet_fields.get(str(rule.condition_value).strip())
            if field in changes and changes[field] != 1:
                errors[field] = "Z tym produktem jest powiązana reguła wymagająca potwierdzonego statusu."
    if errors:
        raise ProductValidationError(errors)
