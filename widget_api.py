"""HTTP routes for the local recipe demonstrator."""

import asyncio
from hashlib import sha256
import json
import logging
from pathlib import Path
from time import monotonic
from uuid import uuid4

from starlette.applications import Starlette
from starlette.requests import ClientDisconnect, Request
from starlette.responses import FileResponse, JSONResponse, RedirectResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from core.recommendations import CATALOG
from core.response_renderer import ResponsePayloadError, recommendation_list, validate_recipe_list
from core.tool_call_validation import _unique_object
from main import (API_ERROR_RESPONSE, CATALOG_ERROR_RESPONSE, INVALID_TOOL_RESPONSE,
                  PAYLOAD_ERROR_RESPONSE, resolve_recommendations)


ENDPOINT = "/api/v1/recommendations"
WEB_ROOT = Path(__file__).resolve().with_name("web")
MAX_BODY_BYTES = 8192
MAX_MESSAGE_LENGTH = 500
REQUEST_TIMEOUT_SECONDS = 18
BRAND_NAME = "Winiary"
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
ADMIN_RECIPE_FIELDS = ("recipe_id", "title_pl", "category", "time_min", "servings")
NUTRIENT_FIELDS = ("kcal", "protein", "fat", "carbs")
INGREDIENT_FIELDS = ("name_pl", "grams_total", "ml_total", "client_sku_id")


def _catalog_version():
    snapshot = vars(CATALOG) | {"recipes": sorted(CATALOG.recipes, key=lambda row: row["recipe_id"])}
    data = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), default=sorted)
    return sha256(data.encode("utf-8")).hexdigest()


CATALOG_VERSION = _catalog_version()


class InvalidRequest(ValueError):
    """A rejected request with a public error code."""


async def _read_message(request: Request) -> str:
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        raise InvalidRequest("unsupported_media_type")

    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BODY_BYTES:
            raise InvalidRequest("body_too_large")
        body.extend(chunk)

    try:
        data = json.loads(body.decode("utf-8"), object_pairs_hook=_unique_object)
        if not isinstance(data, dict) or set(data) != {"message"} or not isinstance(data["message"], str):
            raise ValueError
        message = data["message"].strip(UNICODE_WHITESPACE)
        message.encode("utf-8")
        if not message:
            raise ValueError
    except (ValueError, RecursionError) as exc:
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
    answer = resolve_recommendations(message, BRAND_NAME, diagnostics=diagnostics, deadline=deadline)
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
                payload["status"], payload.get("code", "-"), CATALOG_VERSION)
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


async def admin_page(request: Request):
    return FileResponse(WEB_ROOT / "admin.html")


async def admin_recipes(request: Request):
    recipes = sorted(CATALOG.recipes, key=lambda recipe: recipe["recipe_id"])
    return JSONResponse(
        {"recipes": [{field: recipe[field] for field in ADMIN_RECIPE_FIELDS} for recipe in recipes]},
        headers={"Cache-Control": "no-store"},
    )


async def demo_page(request: Request):
    return FileResponse(WEB_ROOT / "index.html")


async def widget_page(request: Request):
    return FileResponse(WEB_ROOT / "widget.html")


app = Starlette(
    routes=[
        Route("/", home),
        Route("/admin", admin_page),
        Route("/api/admin/recipes", admin_recipes),
        Route("/demo/winiary", demo_page),
        Route("/widget", widget_page),
        Route(ENDPOINT, recommendations_endpoint, methods=["POST"]),
        Mount("/assets", app=StaticFiles(directory=WEB_ROOT / "assets")),
    ],
    exception_handlers={405: method_not_allowed},
)
