"""Username and password generation.

Username: first name, accents and non-letters removed, lowercased; a numeric
suffix (2, 3, ...) is added when taken.

Password: always 12 lowercase letters, built from up to 4 letters of the
normalized name plus two different Italian Christmas words whose lengths add
up to what is missing (8 to 11 letters). One combination is picked at random
with the system's secure random source.
"""

import secrets
import unicodedata
from collections.abc import Callable, Iterable
from itertools import permutations

PASSWORD_LENGTH = 12
NAME_PREFIX_MAX = 4

# Italian Christmas words, no accents, easy to type on a phone. Grouped by length.
CHRISTMAS_WORDS: dict[int, tuple[str, ...]] = {
    4: ("neve", "pino", "dono", "luce", "gelo", "elfo", "coro", "noce", "magi", "lume", "pace", "lana"),
    5: (
        "renna",
        "palla",
        "festa",
        "abete",
        "babbo",
        "calza",
        "dolce",
        "canto",
        "gioia",
        "mirra",
        "miele",
        "ceppo",
        "gnomo",
        "brina",
        "pigna",
    ),
    6: ("stella", "slitta", "angelo", "regalo", "fiocco", "cometa", "natale", "befana", "camino", "albero"),
    7: ("presepe", "pandoro", "torrone", "campana", "candela", "vischio", "pupazzo"),
}

ALL_WORDS: tuple[str, ...] = tuple(w for words in CHRISTMAS_WORDS.values() for w in words)


def normalize_name(name: str) -> str:
    """'Lúcia Maria' -> 'lucia'. Returns '' if the first name has no letters."""
    first = name.strip().split()[0] if name.strip() else ""
    decomposed = unicodedata.normalize("NFKD", first)
    return "".join(c for c in decomposed if c.isascii() and c.isalpha()).lower()


def make_username(name: str, taken: Iterable[str]) -> str:
    """Return the normalized first name, adding 2, 3, 4... if already taken."""
    base = normalize_name(name) or "guest"
    taken_set = set(taken)
    if base not in taken_set:
        return base
    n = 2
    while f"{base}{n}" in taken_set:
        n += 1
    return f"{base}{n}"


def password_candidates(name: str) -> list[str]:
    """Every valid password for this name (name prefix + two different words, 12 letters)."""
    prefix = (normalize_name(name) or "x")[:NAME_PREFIX_MAX]
    missing = PASSWORD_LENGTH - len(prefix)
    return [prefix + a + b for a, b in permutations(ALL_WORDS, 2) if len(a) + len(b) == missing]


def make_password(name: str, is_taken: Callable[[str], bool] = lambda _: False) -> str:
    """Pick a random password for this name that is not already in use."""
    candidates = password_candidates(name)
    while candidates:
        choice = secrets.choice(candidates)
        if not is_taken(choice):
            return choice
        candidates.remove(choice)
    raise RuntimeError("No password left for this name")
