"""Install and initialize the administration catalog in the configured database."""

from core.catalog_storage import prepare_catalog_storage


if __name__ == "__main__":
    try:
        version, created = prepare_catalog_storage()
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc

    if created:
        print(f"Zapisano początkową publikację katalogu (wersja {version}).")
    else:
        print(f"Katalog jest już przygotowany. Aktywna wersja: {version}.")
