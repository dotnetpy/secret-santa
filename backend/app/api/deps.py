"""Shared route dependencies: the database session and the logged-in user."""

from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.config import Settings, get_settings
from backend.app.core.db import get_session
from backend.app.models import Person
from backend.app.services.auth import SessionClaims, decode_token

SESSION_COOKIE = "session"

DbSession = Annotated[Session, Depends(get_session)]
AppSettings = Annotated[Settings, Depends(get_settings)]


def current_claims(
    settings: AppSettings, session_token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None
) -> SessionClaims:
    claims = decode_token(session_token, settings) if session_token else None
    if claims is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not_logged_in")
    return claims


Claims = Annotated[SessionClaims, Depends(current_claims)]


def load_person(claims: SessionClaims, session: Session) -> Person | None:
    """The person behind a session, or None if deleted or logged out by a password reset."""
    if claims.role != "person" or claims.person_id is None:
        return None
    person = session.get(Person, claims.person_id)
    if person is None or person.token_version != claims.token_version:
        return None
    return person


def require_admin(claims: Claims) -> None:
    if claims.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "admin_only")


def require_person(claims: Claims, session: DbSession) -> Person:
    person = load_person(claims, session)
    if person is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not_logged_in")
    return person


CurrentPerson = Annotated[Person, Depends(require_person)]
