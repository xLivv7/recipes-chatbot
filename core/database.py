import os
from sqlalchemy import (CheckConstraint, Column, DateTime, Float, ForeignKey, ForeignKeyConstraint, Integer, Sequence,
                        String, UniqueConstraint, create_engine, func)
from sqlalchemy.orm import relationship, declarative_base, sessionmaker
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

class ClientSku(Base):
    __tablename__ = 'client_skus'
    id = Column(String, primary_key=True)
    client_id = Column(Integer, ForeignKey('clients.id'))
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
    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(Integer, ForeignKey('clients.id'))
    concept_id = Column(String, ForeignKey('ingredients.id'))
    rule_order = Column(Integer)
    condition_type = Column(String) # np. 'diet', 'protein_preference', 'nutrition_goal'
    condition_value = Column(String) # np. 'vegan'
    preferred_sku_id = Column(String, ForeignKey('client_skus.id'))

class Recipe(Base):
    __tablename__ = 'recipes'
    id = Column(String, primary_key=True)
    title_pl = Column(String, nullable=False)
    category = Column(String)
    dish_type = Column(String)
    time_min = Column(Integer)
    servings = Column(Float) 
    ingredients_data = Column(JSONB) 
    steps_pl = Column(JSONB)


ADMIN_SKU_SEQUENCE = Sequence("admin_sku_code_seq")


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
