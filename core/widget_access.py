"""Store and check per-brand activation and browser embedding policy."""

from dataclasses import dataclass
from datetime import UTC, datetime
import re
from urllib.parse import urlsplit

from sqlalchemy import inspect
from sqlalchemy.dialects.postgresql import insert

from core.database import SessionLocal, WidgetAccess


_HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)*[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_CONFIG_FIELDS = {"enabled", "expires_at", "allowed_origins"}


class WidgetAccessValidationError(ValueError):
    pass


class WidgetAccessNotReady(RuntimeError):
    pass


class WidgetInactive(RuntimeError):
    pass


@dataclass(frozen=True)
class AccessSettings:
    enabled: bool = False
    expires_at: datetime | None = None
    allowed_origins: tuple[str, ...] = ()

    @property
    def state(self):
        if not self.enabled:
            return "disabled"
        if self.expires_at is not None and self.expires_at <= datetime.now(UTC):
            return "expired"
        return "active"

    def payload(self):
        return {"enabled": self.enabled, "state": self.state,
                "expires_at": self.expires_at.isoformat() if self.expires_at is not None else None,
                "allowed_origins": list(self.allowed_origins)}

    def frame_policy(self):
        # Both nested frames must accept the SaaS origin and the approved outer origin.
        return "frame-ancestors " + " ".join(("'self'", *self.allowed_origins))


def _normalize_origin(value, *, allow_local):
    invalid = WidgetAccessValidationError(
        "Podaj adres HTTPS witryny zawierający tylko nazwę hosta i opcjonalny port."
    )
    if not isinstance(value, str) or not 1 <= len(value) <= 300:
        raise invalid
    if not value.isascii() or not value.isprintable() or any(char.isspace() for char in value) or re.search(r"[\\@?#]", value):
        raise invalid
    try:
        parsed = urlsplit(value)
        host, port = parsed.hostname, parsed.port
    except ValueError:
        raise invalid from None
    if host is None or len(host) > 253 or not _HOST.fullmatch(host) or parsed.path not in ("", "/"):
        raise invalid
    if not re.fullmatch(r"[A-Za-z0-9.-]+(?::[0-9]{1,5})?", parsed.netloc) or port == 0:
        raise invalid
    local = host in {"localhost", "127.0.0.1"}
    # CSP host sources match DNS names and the special loopback IPv4 address.
    if host.rsplit(".", 1)[-1].isdigit() and host != "127.0.0.1":
        raise invalid
    if parsed.scheme != "https" and not (allow_local and local and parsed.scheme == "http"):
        raise invalid
    if port is None or port == (443 if parsed.scheme == "https" else 80):
        return f"{parsed.scheme}://{host}"
    return f"{parsed.scheme}://{host}:{port}"


def validate_access_settings(data, *, allow_local=False):
    if not isinstance(data, dict) or data.keys() != _CONFIG_FIELDS or type(data["enabled"]) is not bool:
        raise WidgetAccessValidationError("Sprawdź pola ustawień widgetu.")
    raw_origins = data["allowed_origins"]
    if not isinstance(raw_origins, list) or len(raw_origins) > 16:
        raise WidgetAccessValidationError("Podaj do 16 zatwierdzonych adresów.")
    origins = tuple(sorted({_normalize_origin(value, allow_local=allow_local) for value in raw_origins}))
    raw_expiry = data["expires_at"]
    expiry = None
    if raw_expiry is not None:
        try:
            if not isinstance(raw_expiry, str) or len(raw_expiry) > 35:
                raise ValueError
            expiry = datetime.fromisoformat(raw_expiry)
            if expiry.tzinfo is None:
                raise ValueError
            expiry = expiry.astimezone(UTC)
        except (ValueError, OverflowError):
            raise WidgetAccessValidationError("Podaj termin ważności z datą, godziną i strefą czasową.") from None
    return AccessSettings(data["enabled"], expiry, origins)


def read_access_settings(client_id, *, require_schema=False):
    with SessionLocal() as db:
        if not inspect(db.connection()).has_table(WidgetAccess.__tablename__):
            if require_schema:
                raise WidgetAccessNotReady
            return AccessSettings()
        row = db.get(WidgetAccess, client_id)
        if row is None:
            return AccessSettings()
        return AccessSettings(row.enabled, row.expires_at, tuple(row.allowed_origins))


def save_access_settings(client_id, data, *, allow_local=False):
    settings = validate_access_settings(data, allow_local=allow_local)
    values = {"enabled": settings.enabled, "expires_at": settings.expires_at,
              "allowed_origins": list(settings.allowed_origins)}
    with SessionLocal.begin() as db:
        if not inspect(db.connection()).has_table(WidgetAccess.__tablename__):
            raise WidgetAccessNotReady
        statement = insert(WidgetAccess).values(client_id=client_id, **values)
        db.execute(statement.on_conflict_do_update(index_elements=[WidgetAccess.client_id], set_={
            field: getattr(statement.excluded, field) for field in values
        }))
    return settings


def require_active_widget(client_id):
    settings = read_access_settings(client_id)
    if settings.state != "active":
        raise WidgetInactive
    return settings
