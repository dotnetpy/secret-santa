import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from backend.app.api.deps import AppSettings, DbSession, require_admin
from backend.app.models import Draw, Membership, Person
from backend.app.schemas import (
    AddMembers,
    DrawCreate,
    DrawDetail,
    DrawSummary,
    DrawUpdate,
    MemberMessage,
    MemberOut,
)
from backend.app.services import draw as draws
from backend.app.services import messages
from backend.app.services.auth import decrypt_password
from backend.app.services.draw import DrawError

router = APIRouter(prefix="/admin/draws", tags=["admin: draws"], dependencies=[Depends(require_admin)])

# Rule violations that are the admin's input, not a missing resource.
_CONFLICTS = {"draw_too_small", "draw_too_big", "draw_name_taken"}


def _error(e: DrawError) -> HTTPException:
    code = status.HTTP_409_CONFLICT if e.code in _CONFLICTS else status.HTTP_404_NOT_FOUND
    return HTTPException(code, e.code)


def _summary(draw: Draw) -> DrawSummary:
    return DrawSummary(
        id=draw.id,
        name=draw.name,
        emoji=draw.emoji,
        color=draw.color,
        budget=draw.budget,
        exchange_date=draw.exchange_date,
        drawn_at=draw.drawn_at,
        member_count=len(draw.memberships),
    )


def _detail(draw: Draw) -> DrawDetail:
    members = sorted(draw.memberships, key=lambda m: m.person.name.lower())
    return DrawDetail(
        **_summary(draw).model_dump(),
        members=[
            MemberOut(
                person_id=m.person_id,
                name=m.person.name,
                username=m.person.username,
                seen=m.revealed_at is not None,
                notified_at=m.notified_at,
            )
            for m in members
        ],
    )


def _get(session: DbSession, draw_id: uuid.UUID) -> Draw:
    draw = session.get(Draw, draw_id, options=[selectinload(Draw.memberships).selectinload(Membership.person)])
    if draw is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "draw_not_found")
    return draw


def _commit_name(session: DbSession) -> None:
    """Commit, turning the unique-name violation into an error code."""
    try:
        session.commit()
    except IntegrityError as e:
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "draw_name_taken") from e


def _name_taken(session: DbSession, name: str, exclude: uuid.UUID | None = None) -> bool:
    query = select(Draw.id).where(func.lower(Draw.name) == name.lower())
    if exclude is not None:
        query = query.where(Draw.id != exclude)
    return session.scalar(query) is not None


@router.get("")
def list_draws(session: DbSession) -> list[DrawSummary]:
    query = select(Draw).options(selectinload(Draw.memberships)).order_by(Draw.created_at)
    return [_summary(d) for d in session.scalars(query)]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_draw(body: DrawCreate, session: DbSession) -> DrawDetail:
    if _name_taken(session, body.name):
        raise HTTPException(status.HTTP_409_CONFLICT, "draw_name_taken")
    draw = Draw(**body.model_dump())
    session.add(draw)
    _commit_name(session)
    return _detail(_get(session, draw.id))


@router.get("/{draw_id}")
def get_draw(draw_id: uuid.UUID, session: DbSession) -> DrawDetail:
    """Draw details and members, with "seen" yes/no. Never the pairs."""
    return _detail(_get(session, draw_id))


@router.patch("/{draw_id}")
def update_draw(draw_id: uuid.UUID, body: DrawUpdate, session: DbSession) -> DrawDetail:
    draw = _get(session, draw_id)
    fields = body.model_dump(exclude_unset=True)
    # name, emoji and color can't be cleared; budget and exchange_date can.
    for key in ("name", "emoji", "color"):
        if fields.get(key, "") is None:
            fields.pop(key)
    if "name" in fields and _name_taken(session, fields["name"], exclude=draw.id):
        raise HTTPException(status.HTTP_409_CONFLICT, "draw_name_taken")
    for key, value in fields.items():
        setattr(draw, key, value)
    _commit_name(session)
    return _detail(draw)


@router.delete("/{draw_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_draw(draw_id: uuid.UUID, session: DbSession) -> None:
    draws.delete_draw(session, _get(session, draw_id))
    session.commit()


@router.post("/{draw_id}/members")
def add_members(draw_id: uuid.UUID, body: AddMembers, session: DbSession) -> DrawDetail:
    """Add people by id. If the draw already ran, it is re-run right away."""
    draw = _get(session, draw_id)
    ids = set(body.person_ids)
    people = list(session.scalars(select(Person).where(Person.id.in_(ids))))
    if len(people) != len(ids):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "person_not_found")
    try:
        draws.add_members(session, draw, people)
    except DrawError as e:
        raise _error(e) from e
    session.commit()
    return _detail(_get(session, draw_id))


@router.delete("/{draw_id}/members/{person_id}")
def remove_member(draw_id: uuid.UUID, person_id: uuid.UUID, session: DbSession) -> DrawDetail:
    """Remove a member. A drawn draw is re-run, or goes back to draft under 3 members."""
    draw = _get(session, draw_id)
    try:
        draws.remove_member(session, draw, person_id)
    except DrawError as e:
        raise _error(e) from e
    session.commit()
    return _detail(_get(session, draw_id))


@router.post("/{draw_id}/run")
def run_draw(draw_id: uuid.UUID, session: DbSession) -> DrawDetail:
    """Run or re-run the draw. Needs at least 3 members."""
    draw = _get(session, draw_id)
    try:
        draws.run_draw(session, draw)
    except DrawError as e:
        raise _error(e) from e
    session.commit()
    return _detail(draw)


@router.get("/{draw_id}/messages")
def draw_messages(draw_id: uuid.UUID, session: DbSession, settings: AppSettings) -> list[MemberMessage]:
    """The "new draw" notice for each member, in their language, with their login and a WhatsApp link. No pairs."""
    draw = _get(session, draw_id)
    out = []
    for m in sorted(draw.memberships, key=lambda m: m.person.name.lower()):
        password = decrypt_password(m.person.password_enc, settings)
        text = messages.new_draw_message(
            draw.name, draw.emoji, m.person.username, password, m.person.lang, settings.public_url
        )
        out.append(
            MemberMessage(
                person_id=m.person_id,
                name=m.person.name,
                text=text,
                whatsapp_url=messages.whatsapp_url(m.person.phone, text),
                notified_at=m.notified_at,
            )
        )
    return out


def _member(draw: Draw, person_id: uuid.UUID) -> Membership:
    membership = next((m for m in draw.memberships if m.person_id == person_id), None)
    if membership is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not_a_member")
    return membership


@router.post("/{draw_id}/members/{person_id}/notified")
def mark_notified(draw_id: uuid.UUID, person_id: uuid.UUID, session: DbSession) -> DrawDetail:
    draw = _get(session, draw_id)
    _member(draw, person_id).notified_at = datetime.now(UTC)
    session.commit()
    return _detail(draw)


@router.delete("/{draw_id}/members/{person_id}/notified")
def unmark_notified(draw_id: uuid.UUID, person_id: uuid.UUID, session: DbSession) -> DrawDetail:
    draw = _get(session, draw_id)
    _member(draw, person_id).notified_at = None
    session.commit()
    return _detail(draw)
