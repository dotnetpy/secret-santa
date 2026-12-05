"""SQLAlchemy models: participants, draws and assignments.

The admin is not stored here; it comes from environment variables.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Participant(Base):
    __tablename__ = "participant"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(Text)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    # Same password encrypted with the server key, so the admin can resend the message.
    password_enc: Mapped[str] = mapped_column(Text)
    # International format, digits only (e.g. "393331234567").
    phone: Mapped[str | None] = mapped_column(String(20))
    lang: Mapped[str] = mapped_column(String(2), default="it", server_default="it")
    wishlist: Mapped[str] = mapped_column(String(500), default="", server_default="")
    wishlist_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revealed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Bumped when the password is regenerated, invalidating old sessions.
    token_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    failed_logins: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (CheckConstraint("lang IN ('it', 'pt', 'en')", name="participant_lang_check"),)


class Draw(Base):
    __tablename__ = "draw"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    size: Mapped[int] = mapped_column(Integer)

    # At most one active draw at a time.
    __table_args__ = (Index("draw_single_active", "is_active", unique=True, postgresql_where=text("is_active")),)


class Assignment(Base):
    __tablename__ = "assignment"

    draw_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("draw.id", ondelete="CASCADE"), primary_key=True)
    giver_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("participant.id", ondelete="CASCADE"), primary_key=True)
    receiver_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("participant.id", ondelete="CASCADE"))

    __table_args__ = (
        UniqueConstraint("draw_id", "receiver_id", name="assignment_draw_receiver_key"),
        CheckConstraint("giver_id <> receiver_id", name="assignment_not_self"),
    )
