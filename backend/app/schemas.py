"""Pydantic models for API requests and responses."""

import re
import uuid
from datetime import datetime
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
