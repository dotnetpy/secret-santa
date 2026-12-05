"""SQLAlchemy models: people, draws and memberships.

- A person is registered once and has a single login.
- A draw is a named Secret Santa group ("Amici del Lavoro", "Famiglia Souza").
- A membership puts a person in a draw. After the draw runs, it also holds
  who that person gives a gift to (receiver_id) and their wishlist for that draw.

The admin is not stored here; it comes from environment variables.
"""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

LANGUAGES = ("it", "pt", "en")
WISHLIST_MAX_LENGTH = 500


class Base(DeclarativeBase):
    pass


class Person(Base):
    __tablename__ = "person"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(Text)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    # Same password encrypted with the server key, so the admin can resend the login message.
    password_enc: Mapped[str] = mapped_column(Text)
    # International format, digits only (e.g. "393331234567").
    phone: Mapped[str | None] = mapped_column(String(20))
    lang: Mapped[str] = mapped_column(String(2), default="it", server_default="it")
    # When the admin sent the WhatsApp message with the login.
    login_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Bumped when the password is regenerated, invalidating old sessions.
    token_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    failed_logins: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    memberships: Mapped[list[Membership]] = relationship(
        back_populates="person", foreign_keys="Membership.person_id", cascade="all, delete-orphan"
    )

    __table_args__ = (CheckConstraint("lang IN ('it', 'pt', 'en')", name="person_lang_check"),)


class Draw(Base):
    __tablename__ = "draw"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    # Shown on the participant's card, e.g. "💼" or "🏠".
    emoji: Mapped[str] = mapped_column(String(16), default="🎁", server_default="🎁")
    # Card accent color as a hex string, e.g. "#c0392b".
    color: Mapped[str] = mapped_column(String(7), default="#c0392b", server_default="#c0392b")
    # Optional extras shown on the card. Budget is free text ("€30", "R$ 100").
    budget: Mapped[str | None] = mapped_column(String(40))
    exchange_date: Mapped[date | None] = mapped_column(Date)
    # None while the draw is a draft; set when the pairs are generated (and on every redraw).
    drawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    memberships: Mapped[list[Membership]] = relationship(back_populates="draw", cascade="all, delete-orphan")


class Membership(Base):
    __tablename__ = "membership"

    draw_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("draw.id", ondelete="CASCADE"), primary_key=True)
    person_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("person.id", ondelete="CASCADE"), primary_key=True)
    # Who this person gives a gift to in this draw. None until the draw runs.
    receiver_id: Mapped[uuid.UUID | None] = mapped_column()
    # Gift ideas for this draw, read by whoever drew this person.
    wishlist: Mapped[str] = mapped_column(String(WISHLIST_MAX_LENGTH), default="", server_default="")
    wishlist_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # First time the person unwrapped the gift; the admin only sees "seen" yes/no.
    revealed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # When the admin sent the "new draw" WhatsApp notice for this draw.
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    draw: Mapped[Draw] = relationship(back_populates="memberships")
    person: Mapped[Person] = relationship(back_populates="memberships", foreign_keys=[person_id])

    __table_args__ = (
        # The receiver must be a member of the same draw.
        ForeignKeyConstraint(
            ["draw_id", "receiver_id"],
            ["membership.draw_id", "membership.person_id"],
            name="membership_receiver_fkey",
        ),
        # Nobody receives twice in the same draw (NULLs are allowed while in draft).
        UniqueConstraint("draw_id", "receiver_id", name="membership_draw_receiver_key"),
        CheckConstraint("receiver_id IS NULL OR receiver_id <> person_id", name="membership_not_self"),
        Index("membership_person_idx", "person_id"),
    )
