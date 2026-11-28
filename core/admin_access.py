"""Accounts, brand permissions and single-use panel invitations."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import scrypt, sha256
from hmac import compare_digest
import re
from secrets import token_bytes, token_urlsafe
from threading import BoundedSemaphore

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError

from core.catalog_brand import SLUG_PATTERN, BrandNotFound, resolve_brand
from core.catalog_storage import lock_brand, record_catalog_version
from core.database import CatalogPublication, Client, PanelAccount, PanelInvitation, PanelMembership, PanelSession, SessionLocal


SESSION_DURATION = timedelta(hours=8)
INVITATION_DURATION = timedelta(hours=24)
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}")
EMAIL_PATTERN = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
PASSWORD_WORKERS = BoundedSemaphore(4)


class AccessError(ValueError):
    def __init__(self, message, status=422):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class PanelUser:
    id: int
    email: str
    is_operator: bool


def _email(value):
    if isinstance(value, str):
        value = value.strip().lower()
        if 3 <= len(value) <= 254 and value.isascii() and value.isprintable() and EMAIL_PATTERN.fullmatch(value):
            return value
    raise AccessError("Podaj poprawny adres e-mail.")


def _password(value, *, new=False):
    if isinstance(value, str):
        try:
            encoded = value.encode()
        except UnicodeError:
            encoded = b""
        if 0 < len(encoded) <= 512 and (not new or len(value) >= 12):
            return encoded
    if new:
        raise AccessError("Użyj hasła o długości co najmniej 12 znaków i maksymalnie 512 bajtów.")
    raise AccessError("Nieprawidłowy e-mail lub hasło.", 401)


def _derive(password, salt):
    if not PASSWORD_WORKERS.acquire(blocking=False):
        raise AccessError("Trwa zbyt wiele prób. Spróbuj za chwilę.", 429)
    try:
        return scrypt(password, salt=salt, n=2**15, r=8, p=3, maxmem=64 * 1024**2)
    finally:
        PASSWORD_WORKERS.release()


def _hash_password(password):
    salt = token_bytes(16)
    return salt.hex() + ":" + _derive(password, salt).hex()


def _matches(password, stored):
    salt, expected = stored.split(":") if stored else ("00" * 16, "00" * 64)
    matches = compare_digest(_derive(password, bytes.fromhex(salt)), bytes.fromhex(expected))
    return stored is not None and matches


def _token_hash(token):
    if isinstance(token, str) and TOKEN_PATTERN.fullmatch(token):
        return sha256(token.encode("ascii")).hexdigest()
    return None


def _new_session(db, account_id, previous):
    now = datetime.now(UTC)
    db.execute(delete(PanelSession).where(PanelSession.expires_at <= now))
    if previous_hash := _token_hash(previous):
        db.execute(delete(PanelSession).where(PanelSession.token_hash == previous_hash))
    token = token_urlsafe(32)
    db.add(PanelSession(token_hash=_token_hash(token), account_id=account_id, expires_at=now + SESSION_DURATION))
    return token


def create_operator(email, password):
    try:
        with SessionLocal.begin() as db:
            db.add(PanelAccount(email=_email(email), password_hash=_hash_password(_password(password, new=True)),
                                is_operator=True))
    except IntegrityError:
        raise AccessError("Konto o tym adresie już istnieje.", 409) from None


def login(email, password, previous=None):
    try:
        email = _email(email)
    except AccessError:
        raise AccessError("Nieprawidłowy e-mail lub hasło.", 401) from None
    password = _password(password)
    with SessionLocal.begin() as db:
        account = db.scalar(select(PanelAccount).where(PanelAccount.email == email))
        if not _matches(password, account.password_hash if account else None):
            raise AccessError("Nieprawidłowy e-mail lub hasło.", 401)
        return _new_session(db, account.id, previous)


def current_user(token):
    if (token_hash := _token_hash(token)) is None:
        return None
    with SessionLocal() as db:
        row = db.execute(select(PanelAccount.id, PanelAccount.email, PanelAccount.is_operator)
                         .join(PanelSession, PanelSession.account_id == PanelAccount.id)
                         .where(PanelSession.token_hash == token_hash,
                                PanelSession.expires_at > datetime.now(UTC))).one_or_none()
    return PanelUser(*row) if row else None


def logout(token):
    if token_hash := _token_hash(token):
        with SessionLocal.begin() as db:
            db.execute(delete(PanelSession).where(PanelSession.token_hash == token_hash))


def workspaces(user):
    with SessionLocal() as db:
        query = select(Client.id, Client.name, Client.slug).order_by(Client.name)
        if not user.is_operator:
            query = query.join(PanelMembership, PanelMembership.client_id == Client.id).where(
                PanelMembership.account_id == user.id)
        brands = [{"id": row.id, "name": row.name, "slug": row.slug} for row in db.execute(query)]
        if user.is_operator:
            initialized = set(db.scalars(select(PanelMembership.client_id).distinct()))
            for brand in brands:
                brand["can_invite_first"] = brand["id"] not in initialized
        return brands


def brand_access(user, slug, *, operator_allowed=False):
    with SessionLocal() as db:
        try:
            brand = resolve_brand(db, slug)
        except BrandNotFound:
            raise AccessError("Nie znaleziono przestrzeni marki.", 404) from None
        if user.is_operator:
            if operator_allowed:
                return brand
            raise AccessError("Ta część panelu jest dostępna dla administratora marki.", 403)
        _require_member(db, brand.client_id, user.id)
        return brand


def _require_member(db, client_id, account_id):
    if db.get(PanelMembership, (client_id, account_id)) is None:
        raise AccessError("Nie masz dostępu do tej części panelu.", 403)


def create_workspace(user, name, slug):
    if not user.is_operator:
        raise AccessError("Tę operację wykonuje operator SaaS.", 403)
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80 or not name.strip().isprintable():
        raise AccessError("Podaj nazwę marki od 1 do 80 znaków.")
    if not isinstance(slug, str) or len(slug) > 63 or not re.fullmatch(SLUG_PATTERN, slug):
        raise AccessError("Użyj małych liter bez polskich znaków, cyfr lub łączników.")
    if slug == "zaproszenie":
        raise AccessError("Ten adres jest zarezerwowany. Wybierz inny.")
    try:
        with SessionLocal.begin() as db:
            brand = Client(name=name.strip(), slug=slug)
            db.add(brand)
            db.flush()
            version_id = record_catalog_version(db, brand.id, "publish")
            db.add(CatalogPublication(client_id=brand.id, version_id=version_id))
            return {"name": brand.name, "slug": slug}
    except IntegrityError:
        raise AccessError("Marka o tej nazwie lub adresie już istnieje.", 409) from None


def _team_scope(db, slug, *, lock=False):
    try:
        return lock_brand(db, slug) if lock else resolve_brand(db, slug).client_id
    except BrandNotFound:
        raise AccessError("Nie znaleziono przestrzeni marki.", 404) from None


def team(user, slug):
    with SessionLocal() as db:
        client_id = _team_scope(db, slug)
        _require_member(db, client_id, user.id)
        members = db.execute(select(PanelAccount.id, PanelAccount.email)
                             .join(PanelMembership, PanelMembership.account_id == PanelAccount.id)
                             .where(PanelMembership.client_id == client_id).order_by(PanelAccount.email))
        invitations = db.execute(select(PanelInvitation.email, PanelInvitation.expires_at)
                                 .where(PanelInvitation.client_id == client_id,
                                        PanelInvitation.expires_at > datetime.now(UTC))
                                 .order_by(PanelInvitation.email))
        return {
            "members": [{"id": row.id, "email": row.email, "is_self": row.id == user.id} for row in members],
            "invitations": [{"email": row.email, "expires_at": row.expires_at.isoformat()} for row in invitations],
        }


def invite(user, slug, email, *, first=False):
    email = _email(email)
    now = datetime.now(UTC)
    with SessionLocal.begin() as db:
        client_id = _team_scope(db, slug, lock=True)
        if first:
            if not user.is_operator:
                raise AccessError("Tę operację wykonuje operator SaaS.", 403)
            if db.scalar(select(PanelMembership.account_id).where(PanelMembership.client_id == client_id).limit(1)):
                raise AccessError("Przestrzeń ma już administratora.", 409)
        else:
            _require_member(db, client_id, user.id)
            if db.scalar(select(PanelAccount.id).join(PanelMembership, PanelMembership.account_id == PanelAccount.id)
                         .where(PanelMembership.client_id == client_id, PanelAccount.email == email)):
                raise AccessError("Ta osoba ma już dostęp do marki.", 409)

        pending = delete(PanelInvitation).where(PanelInvitation.client_id == client_id)
        db.execute(pending if first else pending.where(PanelInvitation.email == email))
        token = token_urlsafe(32)
        db.add(PanelInvitation(token_hash=_token_hash(token), client_id=client_id, email=email,
                               expires_at=now + INVITATION_DURATION))
        return token


def accept_invite(token, password, previous=None):
    token_hash = _token_hash(token)
    invalid = AccessError("Zaproszenie jest nieważne lub wygasło.", 410)
    if token_hash is None:
        raise invalid
    with SessionLocal.begin() as db:
        client_id = db.scalar(select(PanelInvitation.client_id).where(PanelInvitation.token_hash == token_hash))
        if client_id is None:
            raise invalid
        # Match the lock order of invitation replacement and team changes.
        db.scalar(select(Client.id).where(Client.id == client_id).with_for_update())
        invitation = db.get(PanelInvitation, token_hash)
        if invitation is None or invitation.expires_at <= datetime.now(UTC):
            raise invalid
        account = db.scalar(select(PanelAccount).where(PanelAccount.email == invitation.email))
        if account is None:
            account_id = db.scalar(insert(PanelAccount).values(
                email=invitation.email, password_hash=_hash_password(_password(password, new=True)),
            ).on_conflict_do_nothing(index_elements=[PanelAccount.email]).returning(PanelAccount.id))
            if account_id is None:
                account = db.scalar(select(PanelAccount).where(PanelAccount.email == invitation.email))
        if account is not None:
            if not _matches(_password(password), account.password_hash):
                raise AccessError("Podaj aktualne hasło do istniejącego konta.", 401)
            if account.is_operator:
                raise AccessError("Użyj osobnego konta administratora marki.", 409)
            account_id = account.id
        db.execute(insert(PanelMembership).values(client_id=client_id, account_id=account_id).on_conflict_do_nothing())
        db.delete(invitation)
        slug = db.scalar(select(Client.slug).where(Client.id == client_id))
        return _new_session(db, account_id, previous), slug


def remove_member(user, slug, account_id):
    with SessionLocal.begin() as db:
        client_id = _team_scope(db, slug, lock=True)
        _require_member(db, client_id, user.id)
        if account_id == user.id:
            raise AccessError("Nie możesz odebrać dostępu własnemu kontu.", 409)
        result = db.execute(delete(PanelMembership).where(PanelMembership.client_id == client_id,
                                                         PanelMembership.account_id == account_id))
        if result.rowcount == 0:
            raise AccessError("Nie znaleziono członka zespołu.", 404)


def cancel_invite(user, slug, email):
    email = _email(email)
    with SessionLocal.begin() as db:
        client_id = _team_scope(db, slug, lock=True)
        _require_member(db, client_id, user.id)
        result = db.execute(delete(PanelInvitation).where(PanelInvitation.client_id == client_id,
                                                         PanelInvitation.email == email))
        if result.rowcount == 0:
            raise AccessError("Nie znaleziono zaproszenia.", 404)
