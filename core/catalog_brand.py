"""Resolve the public brand identifier and scope working recipes."""

from dataclasses import dataclass
import re

from sqlalchemy import BigInteger, column, func, insert, inspect, select, true
from sqlalchemy.dialects.postgresql import JSONB

from core.database import ADMIN_RECIPE_SEQUENCE, CatalogVersion, Client, Recipe
from core.validation.constants import RECIPE_ID_PATTERN


BRAND_NAME = "Winiary"
DEFAULT_BRAND_SLUG = "winiary"
SLUG_PATTERN = r"[a-z0-9]+(?:-[a-z0-9]+)*"


@dataclass(frozen=True)
class Brand:
    client_id: int
    slug: str
    name: str


class BrandNotFound(LookupError):
    pass


def has_column(db, model, name):
    return any(column["name"] == name for column in inspect(db.connection()).get_columns(model.__tablename__))


def resolve_brand(db, slug):
    if len(slug) > 63 or not re.fullmatch(SLUG_PATTERN, slug):
        raise BrandNotFound
    if has_column(db, Client, "slug"):
        predicate = Client.slug == slug
    elif slug == DEFAULT_BRAND_SLUG:
        predicate = Client.name == BRAND_NAME
    else:
        raise BrandNotFound
    row = db.execute(select(Client.id, Client.name).where(predicate)).one_or_none()
    if row is None:
        raise BrandNotFound
    return Brand(row.id, slug, row.name)


def recipes_for_client(db, client_id):
    query = select(Recipe)
    if has_column(db, Recipe, "client_id"):
        return query.where(Recipe.client_id == client_id)
    # Only the legacy Winiary context may use the original unowned recipe table.
    if resolve_brand(db, DEFAULT_BRAND_SLUG).client_id != client_id:
        raise BrandNotFound
    return query


def insert_working_recipe(db, client_id, recipe):
    if has_column(db, Recipe, "client_id"):
        recipe.client_id = client_id
        db.add(recipe)
    else:
        fields = {field.name: getattr(recipe, field.name) for field in Recipe.__table__.columns
                  if field.name != "client_id"}
        db.execute(insert(Recipe).values(**fields))


def allocate_recipe_id(db, client_id):
    if has_column(db, Recipe, "client_id"):
        return f"R{db.scalar(select(ADMIN_RECIPE_SEQUENCE.next_value())):03d}"
    highest = db.scalar(select(func.max(func.substr(Recipe.id, 2).cast(BigInteger)))
                        .where(Recipe.id.op("~")(RECIPE_ID_PATTERN)))
    historical = None
    if inspect(db.connection()).has_table(CatalogVersion.__tablename__):
        # A restored catalog may leave IDs visible only in history.
        history = func.jsonb_array_elements(CatalogVersion.catalog["recipes"]).table_valued(column("value", JSONB))
        recipe_id = history.c.value["recipe_id"].astext
        historical = db.scalar(
            select(func.max(func.substr(recipe_id, 2).cast(BigInteger)))
            .select_from(CatalogVersion).join(history, true())
            .where(CatalogVersion.client_id == client_id, recipe_id.op("~")(RECIPE_ID_PATTERN))
        )
    return f"R{max(highest or 0, historical or 0) + 1:03d}"
