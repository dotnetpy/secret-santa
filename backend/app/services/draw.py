"""Secret Santa draws: the cycle algorithm and every change to a draw's members.

The draw itself is a single random cycle: shuffle the participants and link each
one to the next, the last one back to the first. A single cycle means nobody draws
themselves, nobody is left out, and there are no closed pairs (A gives to B and B
gives to A).

The composite foreign key (draw_id, receiver_id) -> membership has no cascade, so
any change that removes memberships from a drawn draw first clears that draw's
receivers, then removes, then re-runs the draw (or resets it to draft if it now
has fewer than MIN_PARTICIPANTS members).
"""

import secrets
import uuid
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from backend.app.models import Draw, Membership, Person

MIN_PARTICIPANTS = 3
MAX_PARTICIPANTS = 50

_rng = secrets.SystemRandom()


class DrawError(Exception):
    """A rule was broken; `code` is the error code returned to the frontend."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def make_cycle[T](ids: Sequence[T]) -> list[tuple[T, T]]:
    """Return (giver, receiver) pairs forming one cycle over all ids."""
    if len(ids) < MIN_PARTICIPANTS:
        raise ValueError(f"A draw needs at least {MIN_PARTICIPANTS} participants")
    if len(set(ids)) != len(ids):
        raise ValueError("Participant ids must be unique")
    order = list(ids)
    _rng.shuffle(order)
    return [(order[i], order[(i + 1) % len(order)]) for i in range(len(order))]


def _clear_receivers(session: Session, draw: Draw) -> None:
    for m in draw.memberships:
        m.receiver_id = None
    session.flush()


def run_draw(session: Session, draw: Draw) -> None:
    """Generate (or regenerate) the pairs of one draw, in the caller's transaction.

    Receivers are cleared and flushed first, so the unique (draw_id, receiver_id)
    constraint never sees two members pointing at the same person mid-update.
    Wishlists are kept. "Seen" is reset, since everyone has a new match to discover.
    """
    if len(draw.memberships) < MIN_PARTICIPANTS:
        raise DrawError("draw_too_small")
    pairs = dict(make_cycle([m.person_id for m in draw.memberships]))
    _clear_receivers(session, draw)
    for m in draw.memberships:
        m.receiver_id = pairs[m.person_id]
        m.revealed_at = None
    draw.drawn_at = datetime.now(UTC)
    session.flush()


def redraw_or_reset(session: Session, draw: Draw) -> None:
    """After members leave a drawn draw: re-run it, or go back to draft if it got too small."""
    if len(draw.memberships) >= MIN_PARTICIPANTS:
        run_draw(session, draw)
    else:
        _clear_receivers(session, draw)
        for m in draw.memberships:
            m.revealed_at = None
        draw.drawn_at = None
        session.flush()


def add_members(session: Session, draw: Draw, people: Iterable[Person]) -> None:
    """Add people (ignoring those already in). A drawn draw is re-run right away."""
    current = {m.person_id for m in draw.memberships}
    new = [p for p in people if p.id not in current]
    if not new:
        return
    if len(current) + len(new) > MAX_PARTICIPANTS:
        raise DrawError("draw_too_big")
    draw.memberships.extend(Membership(person=p) for p in new)
    session.flush()
    if draw.drawn_at is not None:
        run_draw(session, draw)


def remove_member(session: Session, draw: Draw, person_id: uuid.UUID) -> None:
    """Remove one person from a draw; a drawn draw is re-run (or reset to draft)."""
    membership = next((m for m in draw.memberships if m.person_id == person_id), None)
    if membership is None:
        raise DrawError("not_a_member")
    was_drawn = draw.drawn_at is not None
    if was_drawn:
        _clear_receivers(session, draw)
    draw.memberships.remove(membership)
    session.flush()
    if was_drawn:
        redraw_or_reset(session, draw)


def delete_draw(session: Session, draw: Draw) -> None:
    """Delete a draw with its memberships (receivers first, so the composite FK holds)."""
    _clear_receivers(session, draw)
    session.delete(draw)
    session.flush()
