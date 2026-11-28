"""Validate and store the appearance of the local Winiary widget."""

import re

from sqlalchemy import inspect

from core.catalog_brand import DEFAULT_BRAND_SLUG, resolve_brand
from core.catalog_storage import lock_brand
from core.database import SessionLocal, WidgetTheme


DEFAULT_THEME = {
    "accent_color": "#992833",
    "background_color": "#fffefa",
    "font_family": "system",
    "font_size": 16,
    "desktop_width": 432,
}
THEME_OPTIONS = {
    "fonts": {"system": "Systemowa", "arial": "Arial", "georgia": "Georgia"},
    "font_size": {"min": 14, "max": 20},
    "desktop_width": {"min": 320, "max": 560},
}


class ThemeValidationError(ValueError):
    def __init__(self, fields):
        super().__init__("Sprawdź ustawienia wyglądu widgetu.")
        self.fields = fields


def validate_theme(data):
    if not isinstance(data, dict) or data.keys() - DEFAULT_THEME.keys():
        raise ThemeValidationError({"form": "Wyślij wyłącznie pola wyglądu widgetu."})

    errors = {}
    theme = {}
    for field in ("accent_color", "background_color"):
        value = data.get(field)
        if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            errors[field] = "Podaj kolor w formacie #RRGGBB."
        else:
            theme[field] = value.lower()

    font = data.get("font_family")
    if not isinstance(font, str) or font not in THEME_OPTIONS["fonts"]:
        errors["font_family"] = "Wybierz jedną z dostępnych czcionek."
    else:
        theme["font_family"] = font

    for field in ("font_size", "desktop_width"):
        value = data.get(field)
        limits = THEME_OPTIONS[field]
        if type(value) is not int or not limits["min"] <= value <= limits["max"]:
            errors[field] = f"Podaj pełną liczbę od {limits['min']} do {limits['max']} px."
        else:
            theme[field] = value
    if errors:
        raise ThemeValidationError(errors)
    return theme


def read_widget_theme(*, brand_slug=DEFAULT_BRAND_SLUG):
    with SessionLocal() as db:
        client_id = resolve_brand(db, brand_slug).client_id
        if inspect(db.connection()).has_table(WidgetTheme.__tablename__):
            theme = db.get(WidgetTheme, client_id)
            if theme is not None:
                return theme.settings
        return DEFAULT_THEME.copy()


def save_widget_theme(data, *, brand_slug=DEFAULT_BRAND_SLUG):
    settings = validate_theme(data)
    with SessionLocal.begin() as db:
        client_id = lock_brand(db, brand_slug)
        # An existing installation can save a theme without rerunning catalog setup.
        WidgetTheme.__table__.create(db.connection(), checkfirst=True)
        theme = db.get(WidgetTheme, client_id)
        if theme is None:
            db.add(WidgetTheme(client_id=client_id, settings=settings))
        else:
            theme.settings = settings
    return settings
