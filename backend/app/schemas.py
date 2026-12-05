"""Pydantic models for API requests and responses."""

import re
import uuid
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, Field, StringConstraints

type Lang = Literal["it", "pt", "en"]
type Role = Literal["admin", "person"]

PersonName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


def _clean_phone(value: object) -> object:
    """'+39 333 123-4567' -> '393331234567'; empty -> None. Other types are left for Pydantic to reject."""
    if value is None or not isinstance(value, str):
        return value
    digits = re.sub(r"\D", "", value)
    return digits or None


# International format, digits only, country code included (E.164 allows up to 15 digits).
Phone = Annotated[Annotated[str, Field(pattern=r"^\d{8,15}$")] | None, BeforeValidator(_clean_phone)]


class HealthResponse(BaseModel):
    status: Literal["ok"]


# --- Auth ---


class LoginRequest(BaseModel):
    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
    password: Annotated[str, Field(min_length=1, max_length=128)]


class MeResponse(BaseModel):
    role: Role
    name: str
    lang: Lang | None


# --- Admin: people ---


class DrawRef(BaseModel):
    id: uuid.UUID
    name: str
    emoji: str


class PersonOut(BaseModel):
    id: uuid.UUID
    name: str
    username: str
    phone: str | None
    lang: Lang
    login_sent_at: datetime | None
    draws: list[DrawRef]


class PersonCreate(BaseModel):
    name: PersonName
    phone: Phone = None
    lang: Lang = "it"


class PersonUpdate(BaseModel):
    name: PersonName | None = None
    phone: Phone = None
    lang: Lang | None = None


class PersonWithPassword(BaseModel):
    """Returned right after creating a person or regenerating their password: the only time it's shown in clear."""

    person: PersonOut
    password: str


# --- Admin: draws ---

DrawName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Emoji = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=16)]
Color = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$", to_lower=True)]


def _blank_to_none(value: object) -> object:
    return value.strip() or None if isinstance(value, str) else value


Budget = Annotated[
    Annotated[str, StringConstraints(max_length=40)] | None,
    BeforeValidator(_blank_to_none),
]


class DrawCreate(BaseModel):
    name: DrawName
    emoji: Emoji = "🎁"
    color: Color = "#c0392b"
    budget: Budget = None
    exchange_date: date | None = None


class DrawUpdate(BaseModel):
    """Only the fields sent are changed; send null to clear budget or exchange_date."""

    name: DrawName | None = None
    emoji: Emoji | None = None
    color: Color | None = None
    budget: Budget = None
    exchange_date: date | None = None


class DrawSummary(BaseModel):
    id: uuid.UUID
    name: str
    emoji: str
    color: str
    budget: str | None
    exchange_date: date | None
    drawn_at: datetime | None
    member_count: int


class MemberOut(BaseModel):
    """A member as the admin sees them: never who they drew."""

    person_id: uuid.UUID
    name: str
    username: str
    seen: bool
    notified_at: datetime | None


class DrawDetail(DrawSummary):
    members: list[MemberOut]


class AddMembers(BaseModel):
    person_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=50)]


# --- Person: my draws ---


class MyDraw(BaseModel):
    """One card on the person's home. Never contains the match's name: that only exists in the PNG."""

    id: uuid.UUID
    name: str
    emoji: str
    color: str
    budget: str | None
    exchange_date: date | None
    drawn: bool
    seen: bool
    my_wishlist: str
    # Gift ideas written by whoever this person gives to; None while the draw is a draft.
    match_wishlist: str | None


class WishlistUpdate(BaseModel):
    wishlist: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


# --- Admin: WhatsApp messages ---


class Message(BaseModel):
    """Text to send, and a WhatsApp link with it prefilled (None when the person has no phone)."""

    text: str
    whatsapp_url: str | None


class MemberMessage(Message):
    person_id: uuid.UUID
    name: str
    notified_at: datetime | None


class Credentials(BaseModel):
    """A person's login, shown to the admin on request (decrypted from the stored copy)."""

    username: str
    password: str
