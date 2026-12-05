from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.core.config import Settings
from backend.app.models import Person
from backend.app.services import auth
from backend.app.services.auth import MAX_FAILED_LOGINS, LoginError, SessionClaims
from backend.app.services.people import create_person
from backend.tests.conftest import ADMIN_PASSWORD


def _new_person(session: Session, settings: Settings, name: str = "Luca Rossi") -> tuple[Person, str]:
    person, password = create_person(session, name, None, "pt", settings)
    session.commit()
    return person, password


# --- Service ---


def test_token_roundtrip(settings: Settings) -> None:
    claims = SessionClaims(role="admin", person_id=None, token_version=0)
    assert auth.decode_token(auth.create_token(claims, settings), settings) == claims


def test_expired_or_tampered_token_is_rejected(settings: Settings) -> None:
    claims = SessionClaims(role="admin", person_id=None, token_version=0)
    old = auth.create_token(claims, settings, now=datetime.now(UTC) - timedelta(days=31))
    assert auth.decode_token(old, settings) is None
    assert auth.decode_token(auth.create_token(claims, settings) + "x", settings) is None
    other = settings.model_copy(update={"jwt_secret": "another-secret-that-is-long-enough!!"})
    assert auth.decode_token(auth.create_token(claims, other), settings) is None


def test_password_encryption_roundtrip(settings: Settings) -> None:
    enc = auth.encrypt_password("lucanevepino", settings)
    assert enc != "lucanevepino"
    assert auth.decrypt_password(enc, settings) == "lucanevepino"


def test_login_is_case_insensitive_on_username(session: Session, settings: Settings) -> None:
    person, password = _new_person(session, settings)
    claims = auth.login(session, "  LUCA ", password, settings)
    assert claims.person_id == person.id


def test_unknown_username(session: Session, settings: Settings) -> None:
    with pytest.raises(LoginError) as e:
        auth.login(session, "nobody", "whatever", settings)
    assert e.value.code == "wrong_credentials"


def test_lockout_after_five_failures(session: Session, settings: Settings) -> None:
    person, password = _new_person(session, settings)
    for _ in range(MAX_FAILED_LOGINS - 1):
        with pytest.raises(LoginError, match="wrong_credentials"):
            auth.login(session, "luca", "wrong", settings)
    with pytest.raises(LoginError, match="locked"):
        auth.login(session, "luca", "wrong", settings)
    # Even the right password is refused while locked.
    with pytest.raises(LoginError, match="locked"):
        auth.login(session, "luca", password, settings)

    person.locked_until = datetime.now(UTC) - timedelta(seconds=1)
    session.commit()
    assert auth.login(session, "luca", password, settings).person_id == person.id
    assert person.failed_logins == 0
    assert person.locked_until is None


def test_success_resets_failure_counter(session: Session, settings: Settings) -> None:
    person, password = _new_person(session, settings)
    for _ in range(MAX_FAILED_LOGINS - 1):
        with pytest.raises(LoginError):
            auth.login(session, "luca", "wrong", settings)
    auth.login(session, "luca", password, settings)
    assert person.failed_logins == 0


# --- HTTP ---


def test_admin_login_sets_httponly_cookie(client: TestClient) -> None:
    r = client.post("/api/auth/login", json={"username": "Admin", "password": ADMIN_PASSWORD})
    assert r.status_code == 200
    assert r.json() == {"role": "admin", "name": "admin", "lang": None}
    cookie = r.headers["set-cookie"]
    assert "session=" in cookie and "HttpOnly" in cookie and "samesite=lax" in cookie.lower()
    assert client.get("/api/me").json()["role"] == "admin"


def test_wrong_admin_password(client: TestClient) -> None:
    r = client.post("/api/auth/login", json={"username": "admin", "password": "nope"})
    assert r.status_code == 401
    assert r.json() == {"detail": "wrong_credentials"}


def test_me_requires_login(client: TestClient) -> None:
    r = client.get("/api/me")
    assert r.status_code == 401
    assert r.json() == {"detail": "not_logged_in"}


def test_person_login_and_logout(client: TestClient, session: Session, settings: Settings) -> None:
    _new_person(session, settings)
    password = _new_person(session, settings, "Ana")[1]
    r = client.post("/api/auth/login", json={"username": "ana", "password": password})
    assert r.json() == {"role": "person", "name": "Ana", "lang": "pt"}
    assert client.get("/api/me").status_code == 200

    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/me").status_code == 401


def test_locked_returns_429(client: TestClient, session: Session, settings: Settings) -> None:
    _new_person(session, settings)
    codes = [client.post("/api/auth/login", json={"username": "luca", "password": "x"}).status_code for _ in range(5)]
    assert codes == [401, 401, 401, 401, 429]
    r = client.post("/api/auth/login", json={"username": "luca", "password": "x"})
    assert r.json() == {"detail": "locked"}


def test_person_cannot_use_admin_routes(client: TestClient, session: Session, settings: Settings) -> None:
    _, password = _new_person(session, settings)
    client.post("/api/auth/login", json={"username": "luca", "password": password})
    r = client.get("/api/admin/people")
    assert r.status_code == 403
    assert r.json() == {"detail": "admin_only"}


def test_production_requires_secrets() -> None:
    with pytest.raises(ValueError, match="JWT_SECRET"):
        Settings(_env_file=None, environment="production", password_key="k", admin_password_hash="h")
