"""Prepare the management panel and create operator accounts."""

import argparse
from getpass import getpass

from sqlalchemy import text

from core.admin_access import AccessError, create_operator
from core.catalog_brand import has_column
from core.catalog_storage import prepare_catalog_storage
from core.database import (
    Base, Client, ClientWebsite, PanelAccount, PanelInvitation, PanelMembership, PanelSession, Recipe, SessionLocal,
    WidgetAccess,
)


def migrate():
    with SessionLocal() as db:
        if not has_column(db, Client, "slug") or not has_column(db, Recipe, "client_id"):
            raise ValueError("Najpierw uruchom migrate_catalog_tenants.py.")
    prepare_catalog_storage()
    with SessionLocal.begin() as db:
        db.execute(text("LOCK TABLE clients IN SHARE ROW EXCLUSIVE MODE"))
        Base.metadata.create_all(db.connection(), tables=[
            PanelAccount.__table__, PanelMembership.__table__, PanelSession.__table__, PanelInvitation.__table__,
            WidgetAccess.__table__, ClientWebsite.__table__,
        ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="Przygotuj tabele panelu w PostgreSQL.")
    operator = commands.add_parser("create-operator", help="Utwórz konto operatora z hasłem wpisywanym w terminalu.")
    operator.add_argument("email")
    args = parser.parse_args()
    try:
        if args.command == "migrate":
            migrate()
            print("Schemat kont, sesji i ustawień widgetu oraz witryn jest gotowy.")
        else:
            password = getpass("Hasło operatora: ")
            if password != getpass("Powtórz hasło: "):
                raise AccessError("Hasła się różnią.")
            create_operator(args.email, password)
            print("Utworzono konto operatora.")
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
