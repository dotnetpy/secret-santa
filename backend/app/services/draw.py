"""Secret Santa draw: a single random cycle.

Shuffle the participants and link each one to the next, the last one back to
the first. A single cycle means nobody draws themselves, nobody is left out,
and there are no closed pairs (A gives to B and B gives to A).
"""

import secrets
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from backend.app.models import Draw

MIN_PARTICIPANTS = 3

_rng = secrets.SystemRandom()


def make_cycle[T](ids: Sequence[T]) -> list[tuple[T, T]]:
    """Return (giver, receiver) pairs forming one cycle over all ids."""
    if len(ids) < MIN_PARTICIPANTS:
        raise ValueError(f"A draw needs at least {MIN_PARTICIPANTS} participants")
    if len(set(ids)) != len(ids):
        raise ValueError("Participant ids must be unique")
    order = list(ids)
    _rng.shuffle(order)
    return [(order[i], order[(i + 1) % len(order)]) for i in range(len(order))]


def run_draw(session: Session, draw: Draw) -> None:
    """Generate (or regenerate) the pairs of one draw, in the caller's transaction.

    Receivers are cleared and flushed first, so the unique (draw_id, receiver_id)
    constraint never sees two members pointing at the same person mid-update.
    Wishlists and other membership data are kept.
    """
    members = list(draw.memberships)
    pairs = dict(make_cycle([m.person_id for m in members]))
    for m in members:
        m.receiver_id = None
    session.flush()
    for m in members:
        m.receiver_id = pairs[m.person_id]
    draw.drawn_at = datetime.now(UTC)
    session.flush()
