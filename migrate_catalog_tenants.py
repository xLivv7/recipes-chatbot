"""Assign ownership to the existing catalog and optionally provision the Knorr demo."""

import argparse

from sqlalchemy import inspect, select, text

from core.database import ADMIN_RECIPE_SEQUENCE, CatalogPublication, Client, SessionLocal, engine


def migrate():
    with engine.begin() as connection:
        connection.exec_driver_sql("LOCK TABLE clients, recipes, client_skus, sku_selection_rules IN SHARE ROW EXCLUSIVE MODE")
        schema = inspect(connection)
        has_slug = any(column["name"] == "slug" for column in schema.get_columns("clients"))
        has_owner = any(column["name"] == "client_id" for column in schema.get_columns("recipes"))
        if has_slug != has_owner:
            raise ValueError("Schemat marek jest niekompletny. Sprawdź poprzednią migrację.")

        if not has_slug:
            names = connection.exec_driver_sql("SELECT name FROM clients").scalars().all()
            if names != ["Winiary"]:
                raise ValueError("Automatyczne przypisanie przepisów wymaga pojedynczej marki Winiary.")
            connection.exec_driver_sql("ALTER TABLE clients ADD COLUMN slug varchar")
            connection.exec_driver_sql("UPDATE clients SET slug = 'winiary' WHERE name = 'Winiary'")
            connection.exec_driver_sql("ALTER TABLE clients ALTER COLUMN slug SET NOT NULL, ADD UNIQUE (slug)")
            connection.exec_driver_sql("ALTER TABLE recipes ADD COLUMN client_id integer REFERENCES clients(id)")
            connection.exec_driver_sql("UPDATE recipes SET client_id = (SELECT id FROM clients WHERE slug = 'winiary')")
            connection.exec_driver_sql("ALTER TABLE recipes ALTER COLUMN client_id SET NOT NULL")
            connection.exec_driver_sql("CREATE INDEX ix_recipes_client_id ON recipes (client_id)")
            connection.exec_driver_sql(
                "ALTER TABLE client_skus ALTER COLUMN client_id SET NOT NULL, "
                "ADD CONSTRAINT uq_client_skus_owner_id UNIQUE (client_id, id)"
            )
            connection.exec_driver_sql(
                "ALTER TABLE sku_selection_rules ALTER COLUMN client_id SET NOT NULL, "
                "ALTER COLUMN preferred_sku_id SET NOT NULL, "
                "ADD CONSTRAINT fk_selection_rule_sku_owner FOREIGN KEY (client_id, preferred_sku_id) "
                "REFERENCES client_skus (client_id, id)"
            )

        if not schema.has_sequence(ADMIN_RECIPE_SEQUENCE.name):
            ADMIN_RECIPE_SEQUENCE.create(connection)
            identifiers = "SELECT id FROM recipes"
            if schema.has_table("catalog_versions"):
                identifiers += """
                    UNION ALL
                    SELECT item ->> 'recipe_id' FROM catalog_versions,
                         LATERAL jsonb_array_elements(catalog -> 'recipes') AS item
                """
            highest = connection.exec_driver_sql(
                "SELECT max(substring(id FROM 2)::bigint) FROM (" + identifiers + ") AS history "
                "WHERE id ~ '^R[0-9]+$'"
            ).scalar()
            if highest:
                connection.execute(
                    text("SELECT setval('admin_recipe_id_seq', :highest)"), {"highest": highest},
                )
        return not has_slug


def seed_knorr_demo():
    # Import only after the migration, so it can also run on old or empty publications.
    from core.admin_catalog import _validate_publication
    from core.catalog_brand import allocate_recipe_id
    from core.catalog_storage import prepare_catalog_storage, record_catalog_version
    from core.database import ClientSku, Recipe, SkuNutrition, SkuSelectionRule, WidgetTheme
    from core.recommendation_catalog import read_working_catalog
    from core.widget_theme import DEFAULT_THEME

    prepare_catalog_storage()
    with SessionLocal.begin() as db:
        # Serialize repeated provisioning, including across processes.
        db.scalar(select(Client.id).where(Client.slug == "winiary").with_for_update())
        current = db.scalar(select(Client.id).where(Client.slug == "knorr"))
        if current is not None:
            publication = db.get(CatalogPublication, current)
            if publication is None:
                raise ValueError("Knorr już istnieje bez publikacji. Dokończ konfigurację tej marki osobno.")
            return publication.version_id

        client = Client(name="Knorr", slug="knorr")
        db.add(client)
        db.flush()
        sku_id = "KNORR_DEMO_BULION"
        db.add(ClientSku(
            id=sku_id, client_id=client.id, concept_id="C007", name_pl="Bulion warzywny Knorr — produkt demonstracyjny",
            energy_kcal_100=7, protein_g_100=0.4, fat_g_100=0.3, carbs_g_100=0.6,
            is_gluten_free=0, is_lactose_free=None,
        ))
        db.flush()
        db.add_all([
            SkuNutrition(sku_id=sku_id, basis="per_100_ml", form="prepared"),
            SkuSelectionRule(client_id=client.id, concept_id="C007", preferred_sku_id=sku_id,
                             condition_type="default", condition_value="any", rule_order=1),
            WidgetTheme(client_id=client.id, settings=DEFAULT_THEME | {
                "accent_color": "#245b37", "background_color": "#f1f7e5",
            }),
            Recipe(
                id=allocate_recipe_id(db, client.id), client_id=client.id,
                title_pl="Zupa ogórkowa — demonstracja Knorr",
                category="lunch", dish_type="zupa", time_min=20, servings=2,
                ingredients_data=[
                    {"concept_id": "C007", "sku_ml": 400, "sku_form": "prepared"},
                    {"concept_id": "C040", "grams": 80},
                ],
                steps_pl=[
                    "Pokrój ogórek w cienkie plasterki.",
                    "Podgrzej gotowy wywar, dodaj ogórek i gotuj na małym ogniu.",
                ],
            ),
        ])
        db.flush()
        catalog = read_working_catalog(db, client_id=client.id)
        _validate_publication(db, client.id, catalog)
        version_id = record_catalog_version(db, client.id, "publish", catalog=catalog)
        db.add(CatalogPublication(client_id=client.id, version_id=version_id))
        return version_id


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-knorr-demo", action="store_true", help="Dodaj demonstracyjny katalog Knorr.")
    args = parser.parse_args()
    try:
        print("Przypisano dane do marek." if migrate() else "Schemat marek jest już przygotowany.")
        if args.with_knorr_demo:
            print(f"Aktywna publikacja Knorr: {seed_knorr_demo()}.")
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
