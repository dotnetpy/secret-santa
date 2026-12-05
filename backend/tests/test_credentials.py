import pytest

from backend.app.services.credentials import (
    ALL_WORDS,
    PASSWORD_LENGTH,
    make_password,
    make_username,
    normalize_name,
    password_candidates,
)


@pytest.mark.parametrize(
    ("name", "expected"),
    [("Lúcia Maria", "lucia"), ("Luca Rossi", "luca"), ("  Zoë ", "zoe"), ("D'Angelo", "dangelo"), ("123", "")],
)
def test_normalize_name(name: str, expected: str) -> None:
    assert normalize_name(name) == expected


def test_username_adds_suffix_when_taken() -> None:
    assert make_username("Luca", []) == "luca"
    assert make_username("Luca Bianchi", ["luca"]) == "luca2"
    assert make_username("Luca", ["luca", "luca2"]) == "luca3"


def test_words_have_no_duplicates() -> None:
    assert len(ALL_WORDS) == len(set(ALL_WORDS))


@pytest.mark.parametrize(("name", "prefix"), [("Luca", "luca"), ("Francesca", "fran"), ("Ugo", "ugo"), ("Al", "al")])
def test_password_shape(name: str, prefix: str) -> None:
    for _ in range(50):
        pwd = make_password(name)
        assert len(pwd) == PASSWORD_LENGTH
        assert pwd.isalpha() and pwd.islower()
        assert pwd.startswith(prefix)


def test_password_uses_two_different_words() -> None:
    for pwd in password_candidates("Luca"):
        rest = pwd[4:]
        a, b = rest[:4], rest[4:]
        assert a in ALL_WORDS and b in ALL_WORDS and a != b


def test_four_letter_name_has_132_passwords() -> None:
    # 12 four-letter words, ordered pairs of different words: 12 * 11.
    assert len(password_candidates("Luca")) == 132


def test_short_names_have_more_options() -> None:
    assert len(password_candidates("Ugo")) > 132
    assert len(password_candidates("Al")) > 132


def test_password_skips_taken_ones() -> None:
    candidates = password_candidates("Luca")
    taken = set(candidates[:-1])
    assert make_password("Luca", is_taken=taken.__contains__) == candidates[-1]


def test_password_raises_when_exhausted() -> None:
    with pytest.raises(RuntimeError):
        make_password("Luca", is_taken=lambda _: True)
