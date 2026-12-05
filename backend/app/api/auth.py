from fastapi import APIRouter, HTTPException, Response, status

from backend.app.api.deps import SESSION_COOKIE, AppSettings, Claims, DbSession, load_person
from backend.app.core.config import Settings
from backend.app.schemas import LoginRequest, MeResponse
from backend.app.services import auth
from backend.app.services.auth import SESSION_DAYS, LoginError

router = APIRouter(tags=["auth"])


def _set_session_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_DAYS * 24 * 3600,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        path="/",
    )


@router.post("/auth/login")
def login(body: LoginRequest, response: Response, session: DbSession, settings: AppSettings) -> MeResponse:
    """Check the credentials (admin or person), set the session cookie and return who logged in."""
    try:
        claims = auth.login(session, body.username, body.password, settings)
    except LoginError as e:
        code = status.HTTP_429_TOO_MANY_REQUESTS if e.code == "locked" else status.HTTP_401_UNAUTHORIZED
        raise HTTPException(code, e.code) from e
    _set_session_cookie(response, auth.create_token(claims, settings), settings)
    if claims.role == "admin":
        return MeResponse(role="admin", name=settings.admin_username, lang=None)
    person = load_person(claims, session)
    assert person is not None
    return MeResponse(role="person", name=person.name, lang=person.lang)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, settings: AppSettings) -> None:
    response.delete_cookie(SESSION_COOKIE, httponly=True, secure=settings.is_production, samesite="lax", path="/")


@router.get("/me")
def me(claims: Claims, session: DbSession, settings: AppSettings) -> MeResponse:
    if claims.role == "admin":
        return MeResponse(role="admin", name=settings.admin_username, lang=None)
    person = load_person(claims, session)
    if person is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not_logged_in")
    return MeResponse(role="person", name=person.name, lang=person.lang)
