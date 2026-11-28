"""HTTP routes for the local recipe demonstrator."""

import asyncio
from hashlib import sha256
from html import escape
import json
import logging
import os
from pathlib import Path
import re
from time import monotonic
from uuid import uuid4

from sqlalchemy.exc import SQLAlchemyError
from starlette.applications import Starlette
from starlette.requests import ClientDisconnect, Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from core.admin_catalog import (
    CatalogConflict, CatalogValidationError, catalog_history, publish_catalog, rollback_catalog_publication,
    undo_catalog_save,
)
from core.admin_products import (
    ProductInUse, ProductNotFound, ProductValidationError, add_product, delete_product, list_products,
    suggest_concepts, update_product,
)
from core.admin_recipes import (
    RecipeNotFound, RecipeValidationError, add_recipe, delete_recipe, get_recipe_card, list_recipes, preview_recipe,
    update_recipe,
)
from core.catalog_brand import DEFAULT_BRAND_SLUG, BrandNotFound, resolve_brand
from core.catalog_storage import CatalogNotReady
from core.database import SessionLocal
from core.http_json import MAX_BODY_BYTES, InvalidRequest, read_json as _read_json
from core.recommendation_catalog import CATALOG, PublicationNotFound, load_active_publication
from core.response_renderer import ResponsePayloadError, recommendation_list, validate_recipe_list
from core.widget_access import WidgetInactive, require_active_widget
from core.widget_theme import (
    DEFAULT_THEME, THEME_OPTIONS, ThemeValidationError, read_widget_theme, save_widget_theme,
)
from main import (API_ERROR_RESPONSE, CATALOG_ERROR_RESPONSE, INVALID_TOOL_RESPONSE,
                  PAYLOAD_ERROR_RESPONSE, resolve_recommendations)
import panel_api


ENDPOINT = "/api/v1/recommendations"
ADMIN_BRAND_SLUG = os.getenv("ADMIN_BRAND_SLUG", DEFAULT_BRAND_SLUG)
WEB_ROOT = Path(__file__).resolve().with_name("web")
MAX_MESSAGE_LENGTH = 500
REQUEST_TIMEOUT_SECONDS = 18
UNICODE_WHITESPACE = "\t\n\v\f\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"
LOGGER = logging.getLogger("uvicorn.error.widget_api")

ERRORS = {
    "invalid_request": (400, "Wpisz pytanie i wyślij je ponownie."),
    "method_not_allowed": (405, "Wyślij pytanie metodą POST."),
    "body_too_large": (413, "Treść żądania jest za duża."),
    "unsupported_media_type": (415, "Wyślij pytanie w formacie JSON."),
    "message_too_long": (422, "Skróć pytanie do 500 znaków."),
    "brand_not_found": (404, "Nie znaleziono katalogu tej marki."),
    "widget_inactive": (403, "Widget tej marki jest nieaktywny."),
    "catalog_unavailable": (503, "Katalog tej marki nie jest jeszcze opublikowany."),
    "catalog_error": (500, CATALOG_ERROR_RESPONSE),
    "invalid_recommendation_payload": (500, PAYLOAD_ERROR_RESPONSE),
    "internal_error": (500, "Nie udało się obsłużyć pytania. Spróbuj ponownie później."),
    "invalid_model_response": (502, INVALID_TOOL_RESPONSE),
    "model_unavailable": (503, API_ERROR_RESPONSE),
    "request_timeout": (504, "Upłynął czas oczekiwania. Spróbuj ponownie."),
}
RECIPE_FIELDS = ("recipe_id", "title_pl", "time_min", "servings", "steps_pl")
NUTRIENT_FIELDS = ("kcal", "protein", "fat", "carbs")
INGREDIENT_FIELDS = ("name_pl", "grams_total", "ml_total", "client_sku_id")


def _catalog_version():
    snapshot = vars(CATALOG) | {"recipes": sorted(CATALOG.recipes, key=lambda row: row["recipe_id"])}
    data = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), default=sorted)
    return sha256(data.encode("utf-8")).hexdigest()


CATALOG_VERSION = _catalog_version()


async def _read_message(request: Request) -> str:
    data = await _read_json(request)
    try:
        if not isinstance(data, dict) or set(data) != {"message"} or not isinstance(data["message"], str):
            raise ValueError
        message = data["message"].strip(UNICODE_WHITESPACE)
        message.encode("utf-8")
        if not message:
            raise ValueError
    except ValueError as exc:
        raise InvalidRequest("invalid_request") from exc
    if len(message) > MAX_MESSAGE_LENGTH:
        raise InvalidRequest("message_too_long")
    return message


def _error(code):
    status, message = ERRORS[code]
    return status, {"status": "error", "code": code, "message": message}


def _public_recipe(recipe):
    return {
        **{field: recipe[field] for field in RECIPE_FIELDS},
        "nutrition_per_serving": {field: recipe["nutrition_per_serving"][field] for field in NUTRIENT_FIELDS},
        "ingredients": [{field: item[field] for field in INGREDIENT_FIELDS if item.get(field) is not None}
                        for item in recipe["ingredients"]],
        "used_skus": [{"client_sku_id": item["client_sku_id"], "name_pl": item["name_pl"]}
                      for item in recipe["used_skus"]],
    }


def _configured_brand(slug):
    with SessionLocal() as db:
        return resolve_brand(db, slug)


def _resolve(message, diagnostics, deadline, *, brand_slug=None):
    brand = _configured_brand(brand_slug or DEFAULT_BRAND_SLUG)
    require_active_widget(brand.client_id)
    version_id, catalog = load_active_publication(brand) if brand_slug is not None else load_active_publication()
    if version_id is not None:
        diagnostics["catalog_version"] = version_id
    routing = {}
    try:
        answer = resolve_recommendations(message, brand.name,
                                         diagnostics=routing, deadline=deadline, catalog=catalog)
    finally:
        diagnostics.update(routing)
    if answer.status == "error":
        return _error(answer.code)
    if answer.status != "recommendations":
        return 200, {"status": answer.status, "message": answer.message}

    recipes = recommendation_list(answer.data)
    validate_recipe_list(recipes)
    return 200, {"status": "recommendations", "recommendations": [_public_recipe(recipe) for recipe in recipes]}


def _respond(request_id, started, diagnostics, status, payload, headers=None):
    LOGGER.info("request_id=%s route=%s elapsed_ms=%.1f status=%s code=%s catalog_version=%s",
                request_id, diagnostics.get("routing_source", "-"), (monotonic() - started) * 1000,
                payload["status"], payload.get("code", "-"), diagnostics.get("catalog_version", CATALOG_VERSION))
    return JSONResponse({**payload, "request_id": request_id}, status_code=status,
                        headers={"Cache-Control": "no-store", **(headers or {})})


async def recommendations_endpoint(request: Request):
    started = monotonic()
    deadline = started + REQUEST_TIMEOUT_SECONDS
    request_id = str(uuid4())
    diagnostics = {}
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT_SECONDS):
            message = await _read_message(request)
            status, payload = await asyncio.to_thread(_resolve, message, diagnostics, deadline, **request.path_params)
            if monotonic() >= deadline:
                raise TimeoutError
    except InvalidRequest as exc:
        status, payload = _error(exc.args[0])
    except ClientDisconnect:
        status, payload = _error("invalid_request")
    except TimeoutError:
        status, payload = _error("request_timeout")
    except ResponsePayloadError:
        status, payload = _error("invalid_recommendation_payload")
    except BrandNotFound:
        status, payload = _error("brand_not_found")
    except WidgetInactive:
        status, payload = _error("widget_inactive")
    except PublicationNotFound:
        status, payload = _error("catalog_unavailable")
    except Exception:
        status, payload = _error("internal_error")
    return _respond(request_id, started, diagnostics, status, payload)


async def method_not_allowed(request: Request, exc):
    response = _respond(str(uuid4()), monotonic(), {}, *_error("method_not_allowed"), headers=exc.headers)
    if request.method == "HEAD":
        response.body = b""
    return response


async def home(request: Request):
    return RedirectResponse("/admin" if panel_api.LOCAL_DEMO and panel_api.is_loopback(request) else panel_api.PANEL_PATH)


def _render_page(filename, *, status=200, **values):
    # The panel, demo and chat iframe must agree on the CSS and JS version.
    checksum = sha256()
    files = [*WEB_ROOT.glob("*.html"), *(WEB_ROOT / "assets").glob("*.css"), *(WEB_ROOT / "assets").glob("*.js")]
    for path in sorted(files):
        checksum.update(path.relative_to(WEB_ROOT).as_posix().encode("utf-8"))
        checksum.update(path.read_bytes())
    values["FRONTEND_VERSION"] = checksum.hexdigest()[:16]
    source = (WEB_ROOT / filename).read_text(encoding="utf-8")
    source = re.sub(r"__([A-Z_]+)__", lambda match: values.get(match[1], match[0]), source)
    return HTMLResponse(source, status_code=status, headers={"Cache-Control": "no-cache"})


def _render_brand_page(filename, brand, **values):
    default_brand = brand.slug == DEFAULT_BRAND_SLUG
    return _render_page(
        filename, BRAND_NAME=escape(brand.name), BRAND_INITIAL=escape(brand.name[:1]), BRAND_SLUG=brand.slug,
        WIDGET_PATH="/widget" if default_brand else f"/widget/{brand.slug}",
        THEME_PATH="/api/widget/theme" if default_brand else f"/api/widget/{brand.slug}/theme",
        RECOMMENDATIONS_PATH=ENDPOINT if default_brand else f"/api/v1/widgets/{brand.slug}/recommendations", **values,
    )


def _frontend_page(filename, brand_slug, **values):
    try:
        return _render_brand_page(filename, _configured_brand(brand_slug), **values)
    except BrandNotFound:
        return HTMLResponse("Nie znaleziono katalogu tej marki.", status_code=404)
    except SQLAlchemyError:
        return HTMLResponse("Katalog jest chwilowo niedostępny.", status_code=503)


def _panel_page(message, status):
    response = _render_page("panel.html", status=status, PANEL_MODE="error", PANEL_ERROR=escape(message))
    response.headers.update(panel_api.NO_STORE)
    return response


async def panel_home(request):
    mode = "workspaces" if request.state.panel_user else "login"
    return _render_page("panel.html", PANEL_MODE=mode, PANEL_ERROR="")


async def invitation_page(request):
    return _render_page("panel.html", PANEL_MODE="invitation", PANEL_ERROR="")


async def admin_page(request: Request):
    local = not hasattr(request.state, "panel_user")
    slug = ADMIN_BRAND_SLUG if local else request.state.brand_slug
    role = "local" if local else "operator" if request.state.panel_user.is_operator else "manager"
    labels = {"local": "Demonstrator lokalny", "operator": "Operator SaaS", "manager": "Administrator marki"}
    return await asyncio.to_thread(
        _frontend_page, "admin.html", slug, PANEL_ROLE=role, PANEL_ROLE_LABEL=labels[role],
        ADMIN_API="/api/admin" if local else f"{panel_api.API_PATH}/{slug}",
        MEMBER_SCRIPT_TYPE="application/json" if role == "operator" else "text/javascript",
        MEMBER_HIDDEN="hidden" if role == "operator" else "", MANAGER_HIDDEN="" if role == "manager" else "hidden",
        SIGNED_IN_HIDDEN="hidden" if local else "",
    )


async def legacy_admin_page(request):
    if panel_api.LOCAL_DEMO:
        return await panel_api.guarded(admin_page, local=True)(request)
    return RedirectResponse(panel_api.PANEL_PATH, headers=panel_api.NO_STORE)


async def _admin_call(request, operation, *args, **kwargs):
    slug = getattr(request.state, "brand_slug", ADMIN_BRAND_SLUG)
    if slug != DEFAULT_BRAND_SLUG:
        kwargs["brand_slug"] = slug
    return await asyncio.to_thread(operation, *args, **kwargs)


async def admin_recipes(request: Request):
    try:
        recipe_id = request.path_params.get("recipe_id")
        if request.method == "PATCH":
            changes = await _read_json(request, max_bytes=128 * 1024)
            updated_id = await _admin_call(request, update_recipe, recipe_id, changes)
            return JSONResponse({"id": updated_id}, headers={"Cache-Control": "no-store"})
        if request.method == "DELETE":
            deleted_id = await _admin_call(request, delete_recipe, recipe_id)
            return JSONResponse({"id": deleted_id}, headers={"Cache-Control": "no-store"})
        if request.method == "POST":
            return await _submit_recipe(request)
        if recipe_id is not None:
            recipe = await _admin_call(request, get_recipe_card, recipe_id)
            if recipe is None:
                raise RecipeNotFound
            return JSONResponse({"recipe": recipe}, headers={"Cache-Control": "no-store"})
        recipes = await _admin_call(request, list_recipes)
        return JSONResponse(recipes, headers={"Cache-Control": "no-store"})
    except RecipeValidationError as exc:
        return JSONResponse({"message": str(exc), "fields": exc.fields}, status_code=422)
    except RecipeNotFound:
        return JSONResponse({"message": "Przepis nie jest już dostępny w katalogu."}, status_code=404)
    except InvalidRequest as exc:
        return JSONResponse({"message": "Nie można odczytać danych przepisu."},
                            status_code=ERRORS[exc.args[0]][0])
    except ClientDisconnect:
        return JSONResponse({"message": "Przerwano połączenie."}, status_code=400)
    except (CatalogNotReady, BrandNotFound):
        return JSONResponse({"message": "Najpierw przygotuj katalog panelu."}, status_code=503)
    except SQLAlchemyError as exc:
        LOGGER.error("Admin recipes operation failed: %s", type(exc).__name__)
        return JSONResponse({"message": "Operacja na katalogu nie powiodła się."}, status_code=503)


async def _submit_recipe(request: Request):
    data = await _read_json(request, max_bytes=128 * 1024)
    if request.url.path.endswith("/preview"):
        option = {"recipe_id": request.path_params["recipe_id"]} if "recipe_id" in request.path_params else {}
        recipe = await _admin_call(request, preview_recipe, data, **option)
        return JSONResponse({"recipe": recipe}, headers={"Cache-Control": "no-store"})
    recipe_id = await _admin_call(request, add_recipe, data)
    return JSONResponse({"id": recipe_id}, status_code=201, headers={"Cache-Control": "no-store"})


async def admin_concepts(request: Request):
    try:
        concepts = await asyncio.to_thread(suggest_concepts, request.query_params.get("q", "")[:120])
    except SQLAlchemyError:
        return JSONResponse({"message": "Nie udało się odczytać konceptów."}, status_code=503)
    return JSONResponse({"concepts": concepts}, headers={"Cache-Control": "no-store"})


async def admin_products(request: Request):
    try:
        if request.method == "DELETE":
            sku_id = await _admin_call(request, delete_product, request.path_params["sku_id"])
            return JSONResponse({"id": sku_id}, headers={"Cache-Control": "no-store"})
        if request.method == "PATCH":
            changes = await _read_json(request)
            sku_id = await _admin_call(request, update_product, request.path_params["sku_id"], changes)
            return JSONResponse({"id": sku_id}, headers={"Cache-Control": "no-store"})
        if request.method == "POST":
            product = await _read_json(request)
            sku_id = await _admin_call(request, add_product, product)
            return JSONResponse({"id": sku_id}, status_code=201, headers={"Cache-Control": "no-store"})
        products = await _admin_call(request, list_products)
        return JSONResponse(products, headers={"Cache-Control": "no-store"})
    except InvalidRequest as exc:
        status, _ = ERRORS[exc.args[0]]
        return JSONResponse({"message": "Nie można odczytać danych produktu."}, status_code=status)
    except ClientDisconnect:
        return JSONResponse({"message": "Przerwano połączenie."}, status_code=400)
    except ProductValidationError as exc:
        return JSONResponse({"message": str(exc), "fields": exc.fields}, status_code=422)
    except ProductNotFound:
        return JSONResponse({"message": "Produkt nie jest już dostępny w katalogu."}, status_code=404)
    except ProductInUse as exc:
        return JSONResponse({"message": str(exc)}, status_code=409)
    except (CatalogNotReady, BrandNotFound):
        return JSONResponse({"message": "Najpierw przygotuj katalog panelu."}, status_code=503)
    except SQLAlchemyError as exc:
        LOGGER.error("Admin products operation failed: %s", type(exc).__name__)
        return JSONResponse({"message": "Operacja na katalogu nie powiodła się."}, status_code=503)


async def admin_catalog(request: Request):
    try:
        operation = request.url.path.rsplit("/", 1)[-1]
        if operation == "history":
            result = await _admin_call(request, catalog_history)
        else:
            data = await _read_json(request)
            allowed = set() if operation == "publish" else {"version_id"}
            if not isinstance(data, dict) or data.keys() - allowed:
                raise CatalogValidationError({"form": "Sprawdź pola żądania."}, "Nieprawidłowe dane operacji.")
            version_id = data.get("version_id")
            if "version_id" in data and (type(version_id) is not int or not 0 < version_id <= 2_147_483_647):
                raise CatalogValidationError({"version_id": "Wybierz poprawny numer wersji."},
                                             "Nieprawidłowe dane operacji.")
            if operation == "publish":
                result = {"version_id": await _admin_call(request, publish_catalog)}
            else:
                restore = undo_catalog_save if operation == "undo-save" else rollback_catalog_publication
                result = {"version_id": await _admin_call(request, restore, version_id)}
        return JSONResponse(result, headers={"Cache-Control": "no-store"})
    except (InvalidRequest, ClientDisconnect) as exc:
        status = ERRORS[exc.args[0]][0] if isinstance(exc, InvalidRequest) else 400
        return JSONResponse({"message": "Nie można odczytać danych operacji."}, status_code=status)
    except CatalogValidationError as exc:
        return JSONResponse({"message": str(exc), "fields": exc.fields}, status_code=422)
    except CatalogConflict as exc:
        return JSONResponse({"message": str(exc)}, status_code=409)
    except (CatalogNotReady, BrandNotFound):
        return JSONResponse({"message": "Najpierw przygotuj katalog panelu."}, status_code=503)
    except SQLAlchemyError as exc:
        LOGGER.error("Admin catalog operation failed: %s", type(exc).__name__)
        return JSONResponse({"message": "Operacja na katalogu nie powiodła się."}, status_code=503)


async def widget_theme(request: Request):
    admin = request.url.path.endswith("/widget-theme")
    try:
        if request.method == "PUT":
            data = await _read_json(request)
            theme = await _admin_call(request, save_widget_theme, data)
        elif admin:
            theme = await _admin_call(request, read_widget_theme)
        else:
            theme = await asyncio.to_thread(read_widget_theme, **request.path_params)
        result = {"theme": theme}
        if admin and request.method == "GET":
            result.update(defaults=DEFAULT_THEME, options=THEME_OPTIONS)
        return JSONResponse(result, headers={"Cache-Control": "no-store"})
    except InvalidRequest as exc:
        return JSONResponse({"message": "Nie można odczytać ustawień motywu."},
                            status_code=ERRORS[exc.args[0]][0])
    except ClientDisconnect:
        return JSONResponse({"message": "Przerwano połączenie."}, status_code=400)
    except ThemeValidationError as exc:
        return JSONResponse({"message": str(exc), "fields": exc.fields}, status_code=422)
    except BrandNotFound:
        return JSONResponse({"message": "Nie znaleziono katalogu tej marki."}, status_code=503 if admin else 404)
    except SQLAlchemyError as exc:
        LOGGER.error("Widget theme operation failed: %s", type(exc).__name__)
        return JSONResponse({"message": "Motyw widgetu jest chwilowo niedostępny."}, status_code=503)


def _public_widget_page(filename, brand_slug):
    try:
        brand = _configured_brand(brand_slug)
        settings = require_active_widget(brand.client_id)
    except BrandNotFound:
        status, message = ERRORS["brand_not_found"]
    except WidgetInactive:
        status, message = ERRORS["widget_inactive"]
    except SQLAlchemyError:
        status, message = 503, "Katalog jest chwilowo niedostępny."
    else:
        response = _render_brand_page(filename, brand)
        response.headers.update({"Cache-Control": "no-store", "Content-Security-Policy": settings.frame_policy()})
        return response
    return HTMLResponse(message, status_code=status, headers={
        "Cache-Control": "no-store", "Content-Security-Policy": "frame-ancestors 'none'",
    })


def demo_page(request: Request):
    return _public_widget_page("index.html", request.path_params["brand_slug"])


def widget_page(request: Request):
    return _public_widget_page("widget.html", request.path_params.get("brand_slug", DEFAULT_BRAND_SLUG))


def embed_page(request: Request):
    return _public_widget_page("embed.html", request.path_params["brand_slug"])


def catalog_routes(prefix, *, local=False):
    endpoints = [
        ("/concepts", admin_concepts, ["GET"]),
        ("/products", admin_products, ["GET", "POST"]),
        ("/products/{sku_id}", admin_products, ["PATCH", "DELETE"]),
        ("/recipes", admin_recipes, ["GET", "POST"]),
        ("/recipes/preview", admin_recipes, ["POST"]),
        ("/recipes/{recipe_id}/preview", admin_recipes, ["POST"]),
        ("/recipes/{recipe_id}", admin_recipes, ["GET", "PATCH", "DELETE"]),
        ("/catalog/history", admin_catalog, ["GET"]),
        ("/catalog/publish", admin_catalog, ["POST"]),
        ("/catalog/undo-save", admin_catalog, ["POST"]),
        ("/catalog/rollback-publication", admin_catalog, ["POST"]),
        ("/widget-theme", widget_theme, ["GET", "PUT"]),
    ]
    return [
        Route(prefix + path, panel_api.guarded(endpoint, permission="history" if path.startswith("/catalog/")
                                             else "catalog", local=local), methods=methods)
        for path, endpoint, methods in endpoints
    ]


PANEL = panel_api.PANEL_PATH
PANEL_API = panel_api.API_PATH
BRAND_API = PANEL_API + "/{brand_slug}"
app = Starlette(
    routes=[
        Route("/", home),
        Route("/admin", legacy_admin_page),
        *catalog_routes("/api/admin", local=True),
        Route(PANEL, panel_api.guarded(panel_home, error_page=_panel_page, signed_out=True)),
        Route(PANEL + "/zaproszenie", panel_api.guarded(invitation_page, error_page=_panel_page, anonymous=True)),
        Route(PANEL + "/{brand_slug}", panel_api.guarded(admin_page, permission="preview", error_page=_panel_page)),
        Route(PANEL_API + "/login", panel_api.guarded(panel_api.login, anonymous=True), methods=["POST"]),
        Route(PANEL_API + "/logout", panel_api.guarded(panel_api.logout, anonymous=True), methods=["POST"]),
        Route(PANEL_API + "/accept", panel_api.guarded(panel_api.accept_invite, anonymous=True), methods=["POST"]),
        Route(PANEL_API + "/workspaces", panel_api.guarded(panel_api.workspaces), methods=["GET", "POST"]),
        Route(BRAND_API + "/first-invitation", panel_api.guarded(panel_api.first_invite), methods=["POST"]),
        Route(BRAND_API + "/widget-access", panel_api.guarded(panel_api.widget_access), methods=["GET", "PUT"]),
        Route(BRAND_API + "/website", panel_api.guarded(panel_api.client_website, permission="preview"),
              methods=["GET", "PUT"]),
        Route(BRAND_API + "/team", panel_api.guarded(panel_api.team, permission="catalog"), methods=["GET", "POST"]),
        Route(BRAND_API + "/team/invitations", panel_api.guarded(panel_api.cancel_invite, permission="catalog"),
              methods=["DELETE"]),
        Route(BRAND_API + "/team/{account_id:int}", panel_api.guarded(panel_api.remove_member, permission="catalog"),
              methods=["DELETE"]),
        *catalog_routes(BRAND_API),
        Route("/demo/{brand_slug}", demo_page),
        Route("/embed/{brand_slug}", embed_page),
        Route("/widget", widget_page),
        Route("/widget/{brand_slug}", widget_page),
        Route("/api/widget/theme", widget_theme),
        Route("/api/widget/{brand_slug}/theme", widget_theme),
        Route(ENDPOINT, recommendations_endpoint, methods=["POST"]),
        Route("/api/v1/widgets/{brand_slug}/recommendations", recommendations_endpoint, methods=["POST"]),
        Mount("/assets", app=StaticFiles(directory=WEB_ROOT / "assets")),
    ],
    exception_handlers={405: method_not_allowed},
)
