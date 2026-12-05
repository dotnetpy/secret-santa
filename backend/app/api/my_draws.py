import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from backend.app.api.deps import CurrentPerson, DbSession
from backend.app.models import Draw, Membership, Person
from backend.app.schemas import MyDraw, WishlistUpdate
from backend.app.services.match_image import render_match_image

router = APIRouter(prefix="/my/draws", tags=["person: my draws"])


def _membership(session: DbSession, person: Person, draw_id: uuid.UUID) -> Membership:
    membership = session.get(Membership, (draw_id, person.id))
    if membership is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not_a_member")
    return membership


def _receiver(session: DbSession, membership: Membership) -> Membership | None:
    if membership.receiver_id is None:
        return None
    return session.get(Membership, (membership.draw_id, membership.receiver_id))


@router.get("")
def my_draws(person: CurrentPerson, session: DbSession) -> list[MyDraw]:
    """One card per draw I'm in: draw info, my wishlist and my match's wishlist (never their name)."""
    memberships = session.scalars(
        select(Membership)
        .where(Membership.person_id == person.id)
        .options(selectinload(Membership.draw))
        .join(Draw)
        .order_by(Draw.created_at)
    ).all()
    cards = []
    for m in memberships:
        receiver = _receiver(session, m)
        cards.append(
            MyDraw(
                id=m.draw.id,
                name=m.draw.name,
                emoji=m.draw.emoji,
                color=m.draw.color,
                budget=m.draw.budget,
                exchange_date=m.draw.exchange_date,
                drawn=m.draw.drawn_at is not None and receiver is not None,
                seen=m.revealed_at is not None,
                my_wishlist=m.wishlist,
                match_wishlist=receiver.wishlist if receiver else None,
            )
        )
    return cards


@router.get(
    "/{draw_id}/match/image",
    response_class=Response,
    responses={200: {"content": {"image/png": {}}, "description": "Who I'm buying for, as a PNG"}},
)
def match_image(
    draw_id: uuid.UUID,
    person: CurrentPerson,
    session: DbSession,
    lang: Annotated[Literal["it", "pt", "en"] | None, Query()] = None,
) -> Response:
    """The match's name as an image, so it never appears in JSON, page source or dev tools.

    Marks the membership as seen the first time. `lang` is the language the person
    is reading the site in; it defaults to their account language.
    """
    membership = _membership(session, person, draw_id)
    receiver = _receiver(session, membership)
    if receiver is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "not_drawn_yet")

    png = render_match_image(membership.draw.name, receiver.person.name, lang or person.lang)
    if membership.revealed_at is None:
        membership.revealed_at = datetime.now(UTC)
        session.commit()
    return Response(png, media_type="image/png", headers={"Cache-Control": "no-store"})


@router.put("/{draw_id}/wishlist", status_code=status.HTTP_204_NO_CONTENT)
def save_wishlist(draw_id: uuid.UUID, body: WishlistUpdate, person: CurrentPerson, session: DbSession) -> None:
    """Save my gift ideas for this draw; whoever drew me reads them."""
    membership = _membership(session, person, draw_id)
    if body.wishlist != membership.wishlist:
        membership.wishlist = body.wishlist
        membership.wishlist_updated_at = datetime.now(UTC)
        session.commit()
