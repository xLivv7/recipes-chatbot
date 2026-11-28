"""HTTP authentication and authorization for the hosted panel."""

import asyncio
from collections import OrderedDict
from ipaddress import ip_address
import logging
import os
from threading import Lock
from time import monotonic
from urllib.parse import urlsplit

from sqlalchemy.exc import SQLAlchemyError
from starlette.requests import ClientDisconnect
from starlette.responses import JSONResponse, RedirectResponse

from core import admin_access as access
from core.catalog_brand import BrandNotFound, resolve_brand
from core.client_website import WebsiteStorageNotReady, WebsiteValidationError, read_website, save_website
from core.database import SessionLocal
from core.http_json import InvalidRequest, read_json
from core.widget_access import (
    WidgetAccessNotReady, WidgetAccessValidationError, read_access_settings, save_access_settings,
)


PANEL_PATH = "/panel-admina"
API_PATH = "/api/panel-admina"
LOCAL_DEMO = os.getenv("ADMIN_LOCAL_DEMO") == "1"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
NO_STORE = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                               "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
}
AUTH_WINDOW = 60
AUTH_ATTEMPTS = 12
AUTH_PEERS = 4096
_attempts = OrderedDict()
_attempts_lock = Lock()
LOGGER = logging.getLogger("uvicorn.error.panel_api")


def is_loopback(request):
    if request.client is None or request.url.hostname not in LOCAL_HOSTS:
        return False
    try:
        return ip_address(request.client.host).is_loopback
    except ValueError:
        return False


def _check_origin(request):
    if request.method not in SAFE_METHODS:
        origin = urlsplit(str(request.url))
        if request.headers.getlist("origin") != [f"{origin.scheme}://{origin.netloc}"]:
            raise access.AccessError("Żądanie pochodzi spoza panelu.", 403)


def _cookie_name(request):
    return "__Host-recipes_panel" if request.url.scheme == "https" else "recipes_panel_local"


def _token(request):
    return request.cookies.get(_cookie_name(request))


def _set_session(request, response, token):
    response.set_cookie(_cookie_name(request), token, path="/", httponly=True,
                        secure=request.url.scheme == "https", samesite="strict",
                        max_age=int(access.SESSION_DURATION.total_seconds()))
    return response


def _rate_limit(request):
    now = monotonic()
    peer = request.client.host if request.client is not None else "-"
    with _attempts_lock:
        while _attempts and next(iter(_attempts.values()))[0] <= now:
            _attempts.popitem(last=False)
        if peer in _attempts:
            expires, count = _attempts[peer]
            if count >= AUTH_ATTEMPTS:
                raise access.AccessError("Zbyt wiele prób. Spróbuj za minutę.", 429)
            _attempts[peer] = (expires, count + 1)
        elif len(_attempts) < AUTH_PEERS:
            _attempts[peer] = (now + AUTH_WINDOW, 1)
        else:
            raise access.AccessError("Zbyt wiele prób. Spróbuj za minutę.", 429)


def json_response(body, status=200):
    return JSONResponse(body, status_code=status, headers=NO_STORE)


def _failure(message, status, error_page):
    if error_page is not None:
        return error_page(message, status)
    return json_response({"message": message}, status)


def guarded(endpoint, *, permission=None, error_page=None, anonymous=False, signed_out=False, local=False):
    async def run(request):
        try:
            if local:
                if not LOCAL_DEMO or not is_loopback(request):
                    raise access.AccessError("Ten adres jest niedostępny.", 404)
            elif LOCAL_DEMO:
                raise access.AccessError("Ten adres jest niedostępny.", 404)
            elif request.url.scheme != "https" and not is_loopback(request):
                raise access.AccessError("Panel wymaga połączenia HTTPS.", 403)
            _check_origin(request)
            if not local:
                user = None if anonymous else await asyncio.to_thread(access.current_user, _token(request))
                if user is None and not anonymous and not signed_out:
                    if error_page is not None:
                        return RedirectResponse(PANEL_PATH, headers=NO_STORE)
                    raise access.AccessError("Zaloguj się do panelu.", 401)
                request.state.panel_user = user
                if permission is not None:
                    slug = request.path_params["brand_slug"]
                    brand = await asyncio.to_thread(access.brand_access, user, slug,
                                                    operator_allowed=permission in {"history", "preview"})
                    request.state.brand_slug = brand.slug
                    request.state.brand = brand
            response = await endpoint(request)
            response.headers.update(NO_STORE)
            return response
        except access.AccessError as exc:
            return _failure(str(exc), exc.status, error_page)
        except (InvalidRequest, ClientDisconnect) as exc:
            status = {"unsupported_media_type": 415, "body_too_large": 413}.get(
                exc.args[0] if isinstance(exc, InvalidRequest) else None, 400)
            return _failure("Nie można odczytać żądania.", status, error_page)
        except SQLAlchemyError as exc:
            LOGGER.error("Panel access operation failed: %s", type(exc).__name__)
            return _failure("Panel jest chwilowo niedostępny. Sprawdź przygotowanie bazy.", 503, error_page)
    return run


async def _fields(request, *names):
    data = await read_json(request)
    if not isinstance(data, dict) or set(data) != set(names):
        raise access.AccessError("Sprawdź pola formularza.")
    return [data[name] for name in names]


async def login(request):
    _rate_limit(request)
    email, password = await _fields(request, "email", "password")
    token = await asyncio.to_thread(access.login, email, password, _token(request))
    return _set_session(request, json_response({"path": PANEL_PATH}), token)


async def accept_invite(request):
    _rate_limit(request)
    invitation, password = await _fields(request, "token", "password")
    token, slug = await asyncio.to_thread(access.accept_invite, invitation, password, _token(request))
    return _set_session(request, json_response({"path": f"{PANEL_PATH}/{slug}"}), token)


async def logout(request):
    await asyncio.to_thread(access.logout, _token(request))
    response = json_response({"path": PANEL_PATH})
    response.delete_cookie(_cookie_name(request), path="/", httponly=True, samesite="strict",
                           secure=request.url.scheme == "https")
    return response


async def workspaces(request):
    user = request.state.panel_user
    if request.method == "POST":
        if not user.is_operator:
            raise access.AccessError("Tę operację wykonuje operator SaaS.", 403)
        name, slug = await _fields(request, "name", "slug")
        brand = await asyncio.to_thread(access.create_workspace, user, name, slug)
        return json_response(brand, 201)
    brands = await asyncio.to_thread(access.workspaces, user)
    return json_response({"email": user.email, "is_operator": user.is_operator, "brands": brands})


def _widget_access_client(slug):
    with SessionLocal() as db:
        return resolve_brand(db, slug).client_id


async def widget_access(request):
    if not request.state.panel_user.is_operator:
        raise access.AccessError("Tę operację wykonuje operator SaaS.", 403)
    try:
        client_id = await asyncio.to_thread(_widget_access_client, request.path_params["brand_slug"])
        if request.method == "PUT":
            data = await read_json(request)
            settings = await asyncio.to_thread(save_access_settings, client_id, data, allow_local=is_loopback(request))
        else:
            settings = await asyncio.to_thread(read_access_settings, client_id, require_schema=True)
    except WidgetAccessValidationError as exc:
        raise access.AccessError(str(exc)) from exc
    except WidgetAccessNotReady:
        raise access.AccessError("Uruchom migrację ustawień panelu.", 503) from None
    except BrandNotFound:
        raise access.AccessError("Nie znaleziono przestrzeni marki.", 404) from None
    return json_response(settings.payload())


async def client_website(request):
    client_id = request.state.brand.client_id
    try:
        if request.method == "PUT":
            if request.state.panel_user.is_operator:
                raise access.AccessError("Adres witryny zapisuje administrator marki.", 403)
            url, = await _fields(request, "url")
            saved = await asyncio.to_thread(save_website, client_id, url)
        else:
            saved = await asyncio.to_thread(read_website, client_id)
    except WebsiteValidationError as exc:
        raise access.AccessError(str(exc)) from exc
    except WebsiteStorageNotReady:
        raise access.AccessError("Uruchom migrację ustawień panelu.", 503) from None
    return json_response({"url": saved})


async def _invite(request, *, first):
    email, = await _fields(request, "email")
    token = await asyncio.to_thread(access.invite, request.state.panel_user,
                                   request.path_params["brand_slug"], email, first=first)
    return json_response({"path": f"{PANEL_PATH}/zaproszenie#{token}"}, 201)


async def first_invite(request):
    if not request.state.panel_user.is_operator:
        raise access.AccessError("Tę operację wykonuje operator SaaS.", 403)
    return await _invite(request, first=True)


async def team(request):
    if request.method == "POST":
        return await _invite(request, first=False)
    return json_response(await asyncio.to_thread(access.team, request.state.panel_user, request.state.brand_slug))


async def remove_member(request):
    account_id = request.path_params["account_id"]
    if account_id > 2_147_483_647:
        raise access.AccessError("Nie znaleziono członka zespołu.", 404)
    await asyncio.to_thread(access.remove_member, request.state.panel_user, request.state.brand_slug, account_id)
    return json_response({})


async def cancel_invite(request):
    email, = await _fields(request, "email")
    await asyncio.to_thread(access.cancel_invite, request.state.panel_user, request.state.brand_slug, email)
    return json_response({})
