"""Registering, editing and deleting people, and (re)generating their passwords."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import Settings
from backend.app.models import Draw, Person
from backend.app.services.auth import decrypt_password, encrypt_password, hash_password
from backend.app.services.credentials import make_password, make_username
from backend.app.services.draw import MIN_PARTICIPANTS, run_draw


def _passwords_in_use(session: Session, settings: Settings) -> set[str]:
    return {decrypt_password(enc, settings) for enc in session.scalars(select(Person.password_enc))}


def _set_new_password(session: Session, person: Person, settings: Settings) -> str:
    taken = _passwords_in_use(session, settings)
    password = make_password(person.name, is_taken=taken.__contains__)
    person.password_hash = hash_password(password)
    person.password_enc = encrypt_password(password, settings)
    return password


def create_person(session: Session, name: str, phone: str | None, lang: str, settings: Settings) -> tuple[Person, str]:
    """Create a person with a generated username and password. Returns the person and the plain password."""
    usernames = session.scalars(select(Person.username))
    person = Person(name=name, username=make_username(name, usernames), phone=phone, lang=lang)
    password = _set_new_password(session, person, settings)
    session.add(person)
    session.flush()
    return person, password


def reset_password(session: Session, person: Person, settings: Settings) -> str:
    """Give the person a new password and log out their existing sessions."""
    password = _set_new_password(session, person, settings)
    person.token_version += 1
    person.login_sent_at = None
    session.flush()
    return password


def delete_person(session: Session, person: Person) -> None:
    """Delete a person, then re-run every drawn draw they were in (or reset it to draft if too small).

    The (draw_id, receiver_id) foreign key has no cascade, so the receivers of every
    affected draw are cleared before the person's memberships go away.
    """
    draws = [m.draw for m in person.memberships]
    drawn = [d for d in draws if d.drawn_at is not None]
    for draw in drawn:
        for m in draw.memberships:
            m.receiver_id = None
    session.flush()

    session.delete(person)
    session.flush()

    for draw in drawn:
        session.refresh(draw, ["memberships"])
        _redraw_or_reset(session, draw)


def _redraw_or_reset(session: Session, draw: Draw) -> None:
    if len(draw.memberships) >= MIN_PARTICIPANTS:
        run_draw(session, draw)
    else:
        draw.drawn_at = None
        session.flush()


def draws_of(person: Person) -> list[Draw]:
    return sorted((m.draw for m in person.memberships), key=lambda d: d.name.lower())
