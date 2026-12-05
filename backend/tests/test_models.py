"""Schema and draw service tests on in-memory SQLite (constraints enforced via foreign_keys=ON)."""

import uuid
from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models import Base, Draw, Membership, Person
from backend.app.services.draw import run_draw


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _record) -> None:  # noqa: ANN001
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s
    engine.dispose()


def _person(name: str) -> Person:
    return Person(name=name, username=name.lower(), password_hash="x", password_enc="x")


def _draw_with(session: Session, name: str, people: list[Person]) -> Draw:
    draw = Draw(name=name)
    draw.memberships = [Membership(person=p) for p in people]
    session.add(draw)
    session.flush()
    return draw


def test_person_can_be_in_several_draws(session: Session) -> None:
    debora, ana, bruno, carla, dino = (_person(n) for n in ("Debora", "Ana", "Bruno", "Carla", "Dino"))
    work = _draw_with(session, "Amici del Lavoro", [debora, ana, bruno])
    family = _draw_with(session, "Famiglia Souza", [debora, carla, dino])
    run_draw(session, work)
    run_draw(session, family)

    assert {m.draw.name for m in debora.memberships} == {"Amici del Lavoro", "Famiglia Souza"}
    for draw in (work, family):
        member_ids = {m.person_id for m in draw.memberships}
        receivers = [m.receiver_id for m in draw.memberships]
        assert set(receivers) == member_ids
        assert draw.drawn_at is not None


def test_redraw_keeps_wishlists(session: Session) -> None:
    people = [_person(n) for n in ("Ana", "Bruno", "Carla", "Dino")]
    draw = _draw_with(session, "Famiglia", people)
    draw.memberships[0].wishlist = "Un libro"
    run_draw(session, draw)
    run_draw(session, draw)
    assert draw.memberships[0].wishlist == "Un libro"
    assert len({m.receiver_id for m in draw.memberships}) == 4


def test_cannot_draw_yourself(session: Session) -> None:
    people = [_person(n) for n in ("Ana", "Bruno", "Carla")]
    draw = _draw_with(session, "Famiglia", people)
    draw.memberships[0].receiver_id = draw.memberships[0].person_id
    with pytest.raises(IntegrityError):
        session.flush()


def test_receiver_must_be_in_same_draw(session: Session) -> None:
    outsider = _person("Zeno")
    session.add(outsider)
    draw = _draw_with(session, "Famiglia", [_person(n) for n in ("Ana", "Bruno", "Carla")])
    draw.memberships[0].receiver_id = outsider.id
    with pytest.raises(IntegrityError):
        session.flush()


def test_nobody_receives_twice(session: Session) -> None:
    draw = _draw_with(session, "Famiglia", [_person(n) for n in ("Ana", "Bruno", "Carla")])
    a, b, c = draw.memberships
    a.receiver_id = c.person_id
    b.receiver_id = c.person_id
    with pytest.raises(IntegrityError):
        session.flush()


def test_draw_names_are_unique(session: Session) -> None:
    session.add_all([Draw(name="Famiglia"), Draw(name="Famiglia", id=uuid.uuid4())])
    with pytest.raises(IntegrityError):
        session.flush()
