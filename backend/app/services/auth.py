"""Password hashing, password encryption, session tokens and login with lockout.

- Passwords are stored as a bcrypt hash (to check logins) and a Fernet-encrypted
  copy (so the admin can resend the generated password).
- Sessions are JWTs carrying the person id (or "admin"), the role and the
  person's token_version, so a password reset invalidates old sessions.
- After MAX_FAILED_LOGINS consecutive failures a username is locked for LOCK_MINUTES.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

import bcrypt
import jwt
from cryptography.fernet import Fernet
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import Settings
from backend.app.models import Person

type Role = Literal["admin", "person"]

ADMIN_SUBJECT = "admin"
SESSION_DAYS = 30
MAX_FAILED_LOGINS = 5
LOCK_MINUTES = 15
JWT_ALGORITHM = "HS256"

# Checked against when the username doesn't exist, so a wrong username takes as long as a wrong password.
_DUMMY_HASH = bcrypt.hashpw(b"not-a-real-password", bcrypt.gensalt()).decode()


class LoginError(Exception):
    """Login failed; `code` is the error code returned to the frontend."""

    def __init__(self, code: Literal["wrong_credentials", "locked"]) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class SessionClaims:
    role: Role
    person_id: uuid.UUID | None
    token_version: int


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:  # Malformed or empty hash.
        return False


def _fernet(settings: Settings) -> Fernet:
    if not settings.password_key:
        raise RuntimeError("PASSWORD_KEY is not set (generate it with scripts/generate_secrets.py)")
    return Fernet(settings.password_key)


def encrypt_password(password: str, settings: Settings) -> str:
    return _fernet(settings).encrypt(password.encode()).decode()


def decrypt_password(token: str, settings: Settings) -> str:
    return _fernet(settings).decrypt(token.encode()).decode()


def as_utc(value: datetime) -> datetime:
    """Postgres returns aware datetimes; SQLite (tests) returns naive ones stored in UTC."""
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def create_token(claims: SessionClaims, settings: Settings, now: datetime | None = None) -> str:
    now = now or datetime.now(UTC)
    payload = {
        "sub": str(claims.person_id) if claims.person_id else ADMIN_SUBJECT,
        "role": claims.role,
        "tv": claims.token_version,
        "iat": now,
        "exp": now + timedelta(days=SESSION_DAYS),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def decode_token(token: str, settings: Settings) -> SessionClaims | None:
    """Return the claims of a valid, unexpired token, or None."""
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[JWT_ALGORITHM])
        role = payload["role"]
        if role == "admin" and payload["sub"] == ADMIN_SUBJECT:
            return SessionClaims(role="admin", person_id=None, token_version=0)
        if role == "person":
            return SessionClaims(role="person", person_id=uuid.UUID(payload["sub"]), token_version=int(payload["tv"]))
    except jwt.InvalidTokenError, KeyError, ValueError, TypeError:
        return None
    return None


def login(session: Session, username: str, password: str, settings: Settings) -> SessionClaims:
    """Check credentials and the lockout. Commits the failure counter; raises LoginError on failure."""
    username = username.strip().lower()

    if settings.admin_password_hash and username == settings.admin_username.lower():
        if verify_password(password, settings.admin_password_hash):
            return SessionClaims(role="admin", person_id=None, token_version=0)
        raise LoginError("wrong_credentials")

    person = session.scalar(select(Person).where(Person.username == username))
    if person is None:
        verify_password(password, _DUMMY_HASH)
        raise LoginError("wrong_credentials")

    now = datetime.now(UTC)
    if person.locked_until and as_utc(person.locked_until) > now:
        raise LoginError("locked")

    if not verify_password(password, person.password_hash):
        person.failed_logins += 1
        locked = person.failed_logins >= MAX_FAILED_LOGINS
        if locked:
            person.failed_logins = 0
            person.locked_until = now + timedelta(minutes=LOCK_MINUTES)
        session.commit()
        raise LoginError("locked" if locked else "wrong_credentials")

    if person.failed_logins or person.locked_until:
        person.failed_logins = 0
        person.locked_until = None
        session.commit()
    return SessionClaims(role="person", person_id=person.id, token_version=person.token_version)
