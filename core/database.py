import os
from sqlalchemy import (Boolean, CheckConstraint, Column, DateTime, Float, ForeignKey, ForeignKeyConstraint, Integer, Sequence,
                        String, UniqueConstraint, create_engine, func)
from sqlalchemy.orm import deferred, declarative_base, sessionmaker
from sqlalchemy.dialects.postgresql import JSONB
from dotenv import load_dotenv

load_dotenv()

engine = create_engine(os.environ.get("DATABASE_URL"))
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Ingredient(Base):
    __tablename__ = 'ingredients'
    id = Column(String, primary_key=True) 
    name_pl = Column(String, nullable=False)

class Nutrient(Base):
    __tablename__ = 'nutrients'
    ingredient_id = Column(String, ForeignKey('ingredients.id'), primary_key=True)
    energy_kcal_100g = Column(Float)
    protein_g_100g = Column(Float)
    fat_g_100g = Column(Float)
    carbs_g_100g = Column(Float)

class DietPolicy(Base):
    __tablename__ = 'diet_policies'
    ingredient_id = Column(String, ForeignKey('ingredients.id'), primary_key=True)
    # flagi 0/1 jako int dla uniknięcia problemów przy importowaniu danych z CSV
    is_vegetarian_ok = Column(Integer, default=1)
    is_vegan_ok = Column(Integer, default=0)
    is_meat = Column(Integer, default=0)
    is_fish = Column(Integer, default=0)
    is_keto_ok = Column(Integer, default=1)
    is_gluten_free = Column(Integer)
    is_lactose_free = Column(Integer, nullable=True)

class Client(Base):
    __tablename__ = 'clients'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, unique=True) 
    slug = deferred(Column(String, unique=True, nullable=False))

class ClientSku(Base):
    __tablename__ = 'client_skus'
    __table_args__ = (UniqueConstraint("client_id", "id", name="uq_client_skus_owner_id"),)
    id = Column(String, primary_key=True)
    client_id = Column(Integer, ForeignKey('clients.id'), nullable=False)
    concept_id = Column(String, ForeignKey('ingredients.id')) 
    name_pl = Column(String)
    energy_kcal_100 = Column(Float)
    protein_g_100 = Column(Float)
    fat_g_100 = Column(Float)
    carbs_g_100 = Column(Float)
    is_gluten_free = Column(Integer)
    is_lactose_free = Column(Integer, nullable=True)

class SkuSelectionRule(Base):
    __tablename__ = 'sku_selection_rules'
    __table_args__ = (
        ForeignKeyConstraint(("client_id", "preferred_sku_id"), ("client_skus.client_id", "client_skus.id"),
                             name="fk_selection_rule_sku_owner"),
    )
    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(Integer, ForeignKey('clients.id'), nullable=False)
    concept_id = Column(String, ForeignKey('ingredients.id'))
    rule_order = Column(Integer)
    condition_type = Column(String) # np. 'diet', 'protein_preference', 'nutrition_goal'
    condition_value = Column(String) # np. 'vegan'
    preferred_sku_id = Column(String, nullable=False)

class Recipe(Base):
    __tablename__ = 'recipes'
    id = Column(String, primary_key=True)
    # Deferred keeps the older single-brand backups readable before migration.
    client_id = deferred(Column(Integer, ForeignKey("clients.id"), index=True, nullable=False))
    title_pl = Column(String, nullable=False)
    category = Column(String)
    dish_type = Column(String)
    time_min = Column(Integer)
    servings = Column(Float) 
    ingredients_data = Column(JSONB) 
    steps_pl = Column(JSONB)


ADMIN_SKU_SEQUENCE = Sequence("admin_sku_code_seq")
ADMIN_RECIPE_SEQUENCE = Sequence("admin_recipe_id_seq")


class SkuNutrition(Base):
    """The basis and form of the four per-100 values stored with a SKU."""

    __tablename__ = "sku_nutrition"
    __table_args__ = (
        CheckConstraint("basis IN ('per_100_g', 'per_100_ml')"),
        CheckConstraint("form IN ('as_sold', 'prepared')"),
    )

    sku_id = Column(String, ForeignKey("client_skus.id", ondelete="CASCADE"), primary_key=True)
    basis = Column(String, nullable=False)
    form = Column(String, nullable=False)


class CatalogVersion(Base):
    __tablename__ = "catalog_versions"
    __table_args__ = (UniqueConstraint("client_id", "id"),)

    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    operation = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    catalog = Column(JSONB, nullable=False)


class CatalogPublication(Base):
    __tablename__ = "catalog_publications"
    __table_args__ = (
        ForeignKeyConstraint(("client_id", "version_id"), ("catalog_versions.client_id", "catalog_versions.id")),
    )

    client_id = Column(Integer, ForeignKey("clients.id"), primary_key=True)
    version_id = Column(Integer, nullable=False)


class WidgetTheme(Base):
    __tablename__ = "widget_themes"

    client_id = Column(Integer, ForeignKey("clients.id"), primary_key=True)
    settings = Column(JSONB, nullable=False)


class WidgetAccess(Base):
    __tablename__ = "widget_access"

    client_id = Column(Integer, ForeignKey("clients.id"), primary_key=True)
    enabled = Column(Boolean, nullable=False, server_default="false")
    expires_at = Column(DateTime(timezone=True))
    allowed_origins = Column(JSONB, nullable=False, server_default="[]")


class ClientWebsite(Base):
    __tablename__ = "client_websites"

    client_id = Column(Integer, ForeignKey("clients.id"), primary_key=True)
    url = Column(String(2048), nullable=False)


class PanelAccount(Base):
    __tablename__ = "panel_accounts"

    id = Column(Integer, primary_key=True)
    email = Column(String(254), nullable=False, unique=True)
    password_hash = Column(String, nullable=False)
    is_operator = Column(Boolean, nullable=False, server_default="false")


class PanelMembership(Base):
    __tablename__ = "panel_memberships"

    client_id = Column(Integer, ForeignKey("clients.id"), primary_key=True)
    account_id = Column(Integer, ForeignKey("panel_accounts.id"), primary_key=True, index=True)


class PanelSession(Base):
    __tablename__ = "panel_sessions"

    token_hash = Column(String(64), primary_key=True)
    account_id = Column(Integer, ForeignKey("panel_accounts.id"), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)


class PanelInvitation(Base):
    __tablename__ = "panel_invitations"
    __table_args__ = (UniqueConstraint("client_id", "email"),)

    token_hash = Column(String(64), primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    email = Column(String(254), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
