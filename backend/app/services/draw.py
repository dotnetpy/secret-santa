"""Secret Santa draw: a single random cycle.

Shuffle the participants and link each one to the next, the last one back to
the first. A single cycle means nobody draws themselves, nobody is left out,
and there are no closed pairs (A gives to B and B gives to A).
"""

import secrets
from collections.abc import Sequence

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
