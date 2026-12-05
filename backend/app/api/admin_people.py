import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from backend.app.api.deps import AppSettings, DbSession, require_admin
from backend.app.models import Membership, Person
from backend.app.schemas import Credentials, DrawRef, Message, PersonCreate, PersonOut, PersonUpdate, PersonWithPassword
from backend.app.services import messages, people
from backend.app.services.auth import decrypt_password

router = APIRouter(prefix="/admin/people", tags=["admin: people"], dependencies=[Depends(require_admin)])


def _out(person: Person) -> PersonOut:
    return PersonOut(
        id=person.id,
        name=person.name,
        username=person.username,
        phone=person.phone,
        lang=person.lang,
        login_sent_at=person.login_sent_at,
        draws=[DrawRef(id=d.id, name=d.name, emoji=d.emoji) for d in people.draws_of(person)],
    )


def _get(session: DbSession, person_id: uuid.UUID) -> Person:
    person = session.get(Person, person_id)
    if person is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "person_not_found")
    return person


@router.get("")
def list_people(session: DbSession) -> list[PersonOut]:
    """Everyone, with the draws they're in and whether their login was sent. No passwords, no pairs."""
    query = (
        select(Person)
        .options(selectinload(Person.memberships).selectinload(Membership.draw))
        .order_by(func.lower(Person.name))
    )
    return [_out(p) for p in session.scalars(query)]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_person(body: PersonCreate, session: DbSession, settings: AppSettings) -> PersonWithPassword:
    person, password = people.create_person(session, body.name, body.phone, body.lang, settings)
    session.commit()
    return PersonWithPassword(person=_out(person), password=password)


@router.patch("/{person_id}")
def update_person(person_id: uuid.UUID, body: PersonUpdate, session: DbSession) -> PersonOut:
    """Edit name, phone or language. The username stays the same, since the login may already be sent."""
    person = _get(session, person_id)
    fields = body.model_dump(exclude_unset=True)
    if fields.get("name") is None:
        fields.pop("name", None)
    if fields.get("lang") is None:
        fields.pop("lang", None)
    for key, value in fields.items():
        setattr(person, key, value)
    session.commit()
    return _out(person)


@router.delete("/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_person(person_id: uuid.UUID, session: DbSession) -> None:
    """Delete a person; drawn draws they were in are re-run (or reset to draft if under 3 members)."""
    people.delete_person(session, _get(session, person_id))
    session.commit()


@router.post("/{person_id}/password")
def reset_password(person_id: uuid.UUID, session: DbSession, settings: AppSettings) -> PersonWithPassword:
    """Generate a new password and log the person out everywhere."""
    person = _get(session, person_id)
    password = people.reset_password(session, person, settings)
    session.commit()
    return PersonWithPassword(person=_out(person), password=password)


@router.get("/{person_id}/credentials")
def credentials(person_id: uuid.UUID, session: DbSession, settings: AppSettings) -> Credentials:
    """Username and current password, so the admin can read them out or resend them by hand."""
    person = _get(session, person_id)
    return Credentials(username=person.username, password=decrypt_password(person.password_enc, settings))


@router.get("/{person_id}/login-message")
def login_message(person_id: uuid.UUID, session: DbSession, settings: AppSettings) -> Message:
    """The login message (link, username, password) in the person's language, with a WhatsApp link."""
    person = _get(session, person_id)
    password = decrypt_password(person.password_enc, settings)
    text = messages.login_message(person.name, person.username, password, person.lang, settings.public_url)
    return Message(text=text, whatsapp_url=messages.whatsapp_url(person.phone, text))


@router.post("/{person_id}/login-sent")
def mark_login_sent(person_id: uuid.UUID, session: DbSession) -> PersonOut:
    person = _get(session, person_id)
    person.login_sent_at = datetime.now(UTC)
    session.commit()
    return _out(person)


@router.delete("/{person_id}/login-sent")
def unmark_login_sent(person_id: uuid.UUID, session: DbSession) -> PersonOut:
    person = _get(session, person_id)
    person.login_sent_at = None
    session.commit()
    return _out(person)
