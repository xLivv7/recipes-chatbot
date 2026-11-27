"""HTTP routes for the local recipe demonstrator."""

import asyncio
from hashlib import sha256
import json
import logging
from pathlib import Path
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
from core.catalog_storage import CatalogNotReady
from core.recommendation_catalog import BRAND_NAME, CATALOG, load_active_publication
from core.response_renderer import ResponsePayloadError, recommendation_list, validate_recipe_list
from core.tool_call_validation import _unique_object
from core.widget_theme import (
    DEFAULT_THEME, THEME_OPTIONS, ThemeBrandUnavailable, ThemeValidationError, read_widget_theme, save_widget_theme,
)
from main import (API_ERROR_RESPONSE, CATALOG_ERROR_RESPONSE, INVALID_TOOL_RESPONSE,
                  PAYLOAD_ERROR_RESPONSE, resolve_recommendations)


ENDPOINT = "/api/v1/recommendations"
WEB_ROOT = Path(__file__).resolve().with_name("web")
MAX_BODY_BYTES = 8192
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


class InvalidRequest(ValueError):
    """A rejected request with a public error code."""


async def _read_json(request: Request, *, max_bytes=MAX_BODY_BYTES):
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        raise InvalidRequest("unsupported_media_type")

    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > max_bytes:
            raise InvalidRequest("body_too_large")
        body.extend(chunk)

    try:
        return json.loads(body.decode("utf-8"), object_pairs_hook=_unique_object)
    except (ValueError, RecursionError) as exc:
        raise InvalidRequest("invalid_request") from exc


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


def _resolve(message, diagnostics, deadline):
    version_id, catalog = load_active_publication()
    if version_id is not None:
        diagnostics["catalog_version"] = version_id
    routing = {}
    try:
        answer = resolve_recommendations(message, BRAND_NAME, diagnostics=routing, deadline=deadline, catalog=catalog)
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
            status, payload = await asyncio.to_thread(_resolve, message, diagnostics, deadline)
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
    except Exception:
        status, payload = _error("internal_error")
    return _respond(request_id, started, diagnostics, status, payload)


async def method_not_allowed(request: Request, exc):
    response = _respond(str(uuid4()), monotonic(), {}, *_error("method_not_allowed"), headers=exc.headers)
    if request.method == "HEAD":
        response.body = b""
    return response


async def home(request: Request):
    return RedirectResponse("/admin")


def _frontend_page(filename):
    # The panel, demo and chat iframe must agree on the CSS and JS version.
    checksum = sha256()
    files = [*WEB_ROOT.glob("*.html"), *(WEB_ROOT / "assets").glob("*.css"), *(WEB_ROOT / "assets").glob("*.js")]
    for path in sorted(files):
        checksum.update(path.relative_to(WEB_ROOT).as_posix().encode("utf-8"))
        checksum.update(path.read_bytes())
    version = checksum.hexdigest()[:16]
    source = (WEB_ROOT / filename).read_text(encoding="utf-8").replace("__FRONTEND_VERSION__", version)
    return HTMLResponse(source, headers={"Cache-Control": "no-cache"})


def admin_page(request: Request):
    return _frontend_page("admin.html")


async def admin_recipes(request: Request):
    try:
        recipe_id = request.path_params.get("recipe_id")
        if request.method == "PATCH":
            changes = await _read_json(request, max_bytes=128 * 1024)
            updated_id = await asyncio.to_thread(update_recipe, recipe_id, changes)
            return JSONResponse({"id": updated_id}, headers={"Cache-Control": "no-store"})
        if request.method == "DELETE":
            deleted_id = await asyncio.to_thread(delete_recipe, recipe_id)
            return JSONResponse({"id": deleted_id}, headers={"Cache-Control": "no-store"})
        if request.method == "POST":
            return await _submit_recipe(request)
        if recipe_id is not None:
            recipe = await asyncio.to_thread(get_recipe_card, recipe_id)
            if recipe is None:
                raise RecipeNotFound
            return JSONResponse({"recipe": recipe}, headers={"Cache-Control": "no-store"})
        recipes = await asyncio.to_thread(list_recipes)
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
    except CatalogNotReady:
        return JSONResponse({"message": "Najpierw przygotuj katalog panelu."}, status_code=503)
    except SQLAlchemyError as exc:
        LOGGER.error("Admin recipes operation failed: %s", type(exc).__name__)
        return JSONResponse({"message": "Operacja na katalogu nie powiodła się."}, status_code=503)


async def _submit_recipe(request: Request):
    data = await _read_json(request, max_bytes=128 * 1024)
    if request.url.path.endswith("/preview"):
        recipe = await asyncio.to_thread(preview_recipe, data, **request.path_params)
        return JSONResponse({"recipe": recipe}, headers={"Cache-Control": "no-store"})
    recipe_id = await asyncio.to_thread(add_recipe, data)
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
            sku_id = await asyncio.to_thread(delete_product, request.path_params["sku_id"])
            return JSONResponse({"id": sku_id}, headers={"Cache-Control": "no-store"})
        if request.method == "PATCH":
            changes = await _read_json(request)
            sku_id = await asyncio.to_thread(update_product, request.path_params["sku_id"], changes)
            return JSONResponse({"id": sku_id}, headers={"Cache-Control": "no-store"})
        if request.method == "POST":
            product = await _read_json(request)
            sku_id = await asyncio.to_thread(add_product, product)
            return JSONResponse({"id": sku_id}, status_code=201, headers={"Cache-Control": "no-store"})
        products = await asyncio.to_thread(list_products)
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
    except CatalogNotReady:
        return JSONResponse({"message": "Najpierw przygotuj katalog panelu."}, status_code=503)
    except SQLAlchemyError as exc:
        LOGGER.error("Admin products operation failed: %s", type(exc).__name__)
        return JSONResponse({"message": "Operacja na katalogu nie powiodła się."}, status_code=503)


async def admin_catalog(request: Request):
    try:
        operation = request.url.path.rsplit("/", 1)[-1]
        if operation == "history":
            result = await asyncio.to_thread(catalog_history)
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
                result = {"version_id": await asyncio.to_thread(publish_catalog)}
            else:
                restore = undo_catalog_save if operation == "undo-save" else rollback_catalog_publication
                result = {"version_id": await asyncio.to_thread(restore, version_id)}
        return JSONResponse(result, headers={"Cache-Control": "no-store"})
    except (InvalidRequest, ClientDisconnect) as exc:
        status = ERRORS[exc.args[0]][0] if isinstance(exc, InvalidRequest) else 400
        return JSONResponse({"message": "Nie można odczytać danych operacji."}, status_code=status)
    except CatalogValidationError as exc:
        return JSONResponse({"message": str(exc), "fields": exc.fields}, status_code=422)
    except CatalogConflict as exc:
        return JSONResponse({"message": str(exc)}, status_code=409)
    except CatalogNotReady:
        return JSONResponse({"message": "Najpierw przygotuj katalog panelu."}, status_code=503)
    except SQLAlchemyError as exc:
        LOGGER.error("Admin catalog operation failed: %s", type(exc).__name__)
        return JSONResponse({"message": "Operacja na katalogu nie powiodła się."}, status_code=503)


async def widget_theme(request: Request):
    try:
        if request.method == "PUT":
            data = await _read_json(request)
            theme = await asyncio.to_thread(save_widget_theme, data)
        else:
            theme = await asyncio.to_thread(read_widget_theme)
        result = {"theme": theme}
        if request.url.path == "/api/admin/widget-theme" and request.method == "GET":
            result.update(defaults=DEFAULT_THEME, options=THEME_OPTIONS)
        return JSONResponse(result, headers={"Cache-Control": "no-store"})
    except InvalidRequest as exc:
        return JSONResponse({"message": "Nie można odczytać ustawień motywu."},
                            status_code=ERRORS[exc.args[0]][0])
    except ClientDisconnect:
        return JSONResponse({"message": "Przerwano połączenie."}, status_code=400)
    except ThemeValidationError as exc:
        return JSONResponse({"message": str(exc), "fields": exc.fields}, status_code=422)
    except ThemeBrandUnavailable:
        return JSONResponse({"message": "W bazie brakuje marki demonstracyjnej Winiary."}, status_code=503)
    except SQLAlchemyError as exc:
        LOGGER.error("Widget theme operation failed: %s", type(exc).__name__)
        return JSONResponse({"message": "Motyw widgetu jest chwilowo niedostępny."}, status_code=503)


def demo_page(request: Request):
    return _frontend_page("index.html")


def widget_page(request: Request):
    return _frontend_page("widget.html")


app = Starlette(
    routes=[
        Route("/", home),
        Route("/admin", admin_page),
        Route("/api/admin/concepts", admin_concepts),
        Route("/api/admin/products", admin_products, methods=["GET", "POST"]),
        Route("/api/admin/products/{sku_id}", admin_products, methods=["PATCH", "DELETE"]),
        Route("/api/admin/recipes", admin_recipes, methods=["GET", "POST"]),
        Route("/api/admin/recipes/preview", admin_recipes, methods=["POST"]),
        Route("/api/admin/recipes/{recipe_id}/preview", admin_recipes, methods=["POST"]),
        Route("/api/admin/recipes/{recipe_id}", admin_recipes, methods=["GET", "PATCH", "DELETE"]),
        Route("/api/admin/catalog/history", admin_catalog),
        Route("/api/admin/catalog/publish", admin_catalog, methods=["POST"]),
        Route("/api/admin/catalog/undo-save", admin_catalog, methods=["POST"]),
        Route("/api/admin/catalog/rollback-publication", admin_catalog, methods=["POST"]),
        Route("/api/admin/widget-theme", widget_theme, methods=["GET", "PUT"]),
        Route("/demo/winiary", demo_page),
        Route("/widget", widget_page),
        Route("/api/widget/theme", widget_theme),
        Route(ENDPOINT, recommendations_endpoint, methods=["POST"]),
        Mount("/assets", app=StaticFiles(directory=WEB_ROOT / "assets")),
    ],
    exception_handlers={405: method_not_allowed},
)
