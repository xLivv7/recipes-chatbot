"""Store an optional, brand-scoped link to the customer's site."""

from ipaddress import ip_address
import re
from urllib.parse import urlsplit, urlunsplit

from sqlalchemy import delete, inspect
from sqlalchemy.dialects.postgresql import insert

from core.database import ClientWebsite, SessionLocal


_DOMAIN = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)*[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.?")


class WebsiteValidationError(ValueError):
    pass


class WebsiteStorageNotReady(RuntimeError):
    pass


def validate_website_url(value):
    if value is None:
        return None
    invalid = "Podaj pełny adres witryny zaczynający się od https:// lub http://."
    if not isinstance(value, str) or not 1 <= len(value) <= 2048:
        raise WebsiteValidationError(invalid)
    if not value.isprintable() or any(character.isspace() for character in value) or "\\" in value:
        raise WebsiteValidationError(invalid)
    try:
        parsed = urlsplit(value)
        host, port = parsed.hostname, parsed.port
        if (parsed.scheme not in {"http", "https"} or not host or parsed.username is not None
                or parsed.netloc.endswith(":") or port == 0 or "%" in host):
            raise ValueError
        if "[" in parsed.netloc and not re.fullmatch(r"\[[^\]]+\](?::[0-9]+)?", parsed.netloc):
            raise ValueError
        try:
            ip = ip_address(host)
        except ValueError:
            host = host.encode("idna").decode("ascii")
            if len(host) > 253 or not _DOMAIN.fullmatch(host) or host.rstrip(".").rsplit(".", 1)[-1].isdigit():
                raise ValueError from None
        else:
            host = f"[{ip}]" if ip.version == 6 else str(ip)
        url = urlunsplit(parsed._replace(netloc=host if port is None else f"{host}:{port}"))
        if len(url) > 2048:
            raise ValueError
        return url
    except (ValueError, UnicodeError):
        raise WebsiteValidationError(invalid) from None


def read_website(client_id):
    with SessionLocal() as db:
        if not inspect(db.connection()).has_table(ClientWebsite.__tablename__):
            raise WebsiteStorageNotReady
        row = db.get(ClientWebsite, client_id)
        return row.url if row is not None else None


def save_website(client_id, value):
    url = validate_website_url(value)
    with SessionLocal.begin() as db:
        if not inspect(db.connection()).has_table(ClientWebsite.__tablename__):
            raise WebsiteStorageNotReady
        if url is None:
            db.execute(delete(ClientWebsite).where(ClientWebsite.client_id == client_id))
        else:
            db.execute(insert(ClientWebsite).values(client_id=client_id, url=url).on_conflict_do_update(
                index_elements=[ClientWebsite.client_id], set_={"url": url},
            ))
    return url
