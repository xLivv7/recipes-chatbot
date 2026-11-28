"""Catalog versions and transactional setup for the local administration panel."""

import json

from sqlalchemy import inspect, select

from core.catalog_brand import BRAND_NAME, DEFAULT_BRAND_SLUG, BrandNotFound, resolve_brand
from core.database import (
    ADMIN_SKU_SEQUENCE, Base, CatalogPublication, CatalogVersion, Client, ClientSku, SessionLocal, SkuNutrition,
    WidgetTheme,
)
from core.recommendation_catalog import read_working_catalog
from core.validation.runner import run_database_validation


# Bases from the imported catalog and the reviewed T012/T030 exceptions.
# Older unconfirmed variants are left without a metadata row for review.
_AS_SOLD_PER_100_G = (
    "WINIARY_MAJONEZ_DEKORACYJNY_400ML",
    "WINIARY_MAJONEZ_LEKKI_300ML",
    "WINIARY_MAJONEZ_OMEGA_36_300ML",
    "WINIARY_KETCHUP_LAGODNY_450G",
    "WINIARY_KETCHUP_PIKANTNY_560G",
    "WINIARY_KETCHUP_BEZ_CUKRU_410G",
    "WINIARY_SOS_AMERYKANSKI_BBQ_348G",
    "WINIARY_SOS_SPAGHETTI_500G",
    "WINIARY_SOS_BOLONSKI_500G",
)
_AS_SOLD_PER_100_ML = (
    "WINIARY_MAJONEZ_WEGANSKI_300ML",
    "WINIARY_SOS_CZOSNKOWY_BUTELKA_300ML",
)
_PREPARED_PER_100_ML = ("WINIARY_BULION_DROBIOWY_160G", "WINIARY_BULION_WARZYWNY_SLOIK_160G")
LEGACY_NUTRITION = (
    dict.fromkeys(_AS_SOLD_PER_100_G, ("per_100_g", "as_sold"))
    | dict.fromkeys(_AS_SOLD_PER_100_ML, ("per_100_ml", "as_sold"))
    | dict.fromkeys(_PREPARED_PER_100_ML, ("per_100_ml", "prepared"))
)


class CatalogNotReady(RuntimeError):
    pass


def get_catalog_publication(db, client_id):
    if inspect(db.connection()).has_table(CatalogPublication.__tablename__):
        return db.get(CatalogPublication, client_id)
    return None


def lock_brand(db, brand_slug):
    brand = resolve_brand(db, brand_slug)
    client_id = db.scalar(select(Client.id).where(Client.id == brand.client_id).with_for_update())
    if client_id is None:
        raise BrandNotFound
    return client_id


def lock_working_catalog(db, brand_slug=DEFAULT_BRAND_SLUG):
    # Snapshots and all writes in the panel are serialized per catalog.
    client_id = lock_brand(db, brand_slug)
    if get_catalog_publication(db, client_id) is None:
        raise CatalogNotReady
    return client_id


def catalog_payload(catalog):
    return json.loads(json.dumps(vars(catalog), default=sorted, allow_nan=False))


def record_catalog_version(db, client_id, operation, *, catalog=None):
    if catalog is None:
        catalog = read_working_catalog(db, client_id=client_id)
    version = CatalogVersion(client_id=client_id, operation=operation, catalog=catalog_payload(catalog))
    db.add(version)
    db.flush()
    return version.id


def prepare_catalog_storage():
    """Install storage and freeze the current recommendations before enabling writes."""
    with SessionLocal.begin() as db:
        try:
            client_id = lock_brand(db, DEFAULT_BRAND_SLUG)
        except BrandNotFound:
            raise ValueError(f"W bazie brakuje katalogu marki {BRAND_NAME}.") from None

        connection = db.connection()
        Base.metadata.create_all(
            connection, tables=[
                SkuNutrition.__table__, CatalogVersion.__table__, CatalogPublication.__table__, WidgetTheme.__table__,
            ],
        )
        ADMIN_SKU_SEQUENCE.create(connection, checkfirst=True)
        published = db.get(CatalogPublication, client_id)
        if published is not None:
            return published.version_id, False

        report = run_database_validation(db, client_id=client_id)
        if report.has_errors:
            raise ValueError(f"Walidacja katalogu wykazała {report.error_count} błędów. Sprawdź validate_db.py.")

        known_skus = select(ClientSku.id).where(ClientSku.client_id == client_id,
                                                ClientSku.id.in_(LEGACY_NUTRITION))
        for sku_id in db.scalars(known_skus):
            basis, form = LEGACY_NUTRITION[sku_id]
            db.add(SkuNutrition(sku_id=sku_id, basis=basis, form=form))
        db.flush()

        version_id = record_catalog_version(db, client_id, "publish")
        db.add(CatalogPublication(client_id=client_id, version_id=version_id))
        return version_id, True
