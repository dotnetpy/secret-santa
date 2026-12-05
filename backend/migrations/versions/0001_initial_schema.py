"""Initial schema: person, draw, membership.

Revision ID: 0001
Revises:
Create Date: 2026-12-05
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "person",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("username", sa.String(64), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("password_enc", sa.Text(), nullable=False),
        sa.Column("phone", sa.String(20), nullable=True),
        sa.Column("lang", sa.String(2), nullable=False, server_default="it"),
        sa.Column("login_sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_logins", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("lang IN ('it', 'pt', 'en')", name="person_lang_check"),
    )
    op.create_table(
        "draw",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False, unique=True),
        sa.Column("emoji", sa.String(16), nullable=False, server_default="🎁"),
        sa.Column("color", sa.String(7), nullable=False, server_default="#c0392b"),
        sa.Column("budget", sa.String(40), nullable=True),
        sa.Column("exchange_date", sa.Date(), nullable=True),
        sa.Column("drawn_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "membership",
        sa.Column("draw_id", sa.Uuid(), sa.ForeignKey("draw.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("person_id", sa.Uuid(), sa.ForeignKey("person.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("receiver_id", sa.Uuid(), nullable=True),
        sa.Column("wishlist", sa.String(500), nullable=False, server_default=""),
        sa.Column("wishlist_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revealed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(
            ["draw_id", "receiver_id"],
            ["membership.draw_id", "membership.person_id"],
            name="membership_receiver_fkey",
        ),
        sa.UniqueConstraint("draw_id", "receiver_id", name="membership_draw_receiver_key"),
        sa.CheckConstraint("receiver_id IS NULL OR receiver_id <> person_id", name="membership_not_self"),
    )
    op.create_index("membership_person_idx", "membership", ["person_id"])


def downgrade() -> None:
    op.drop_index("membership_person_idx", table_name="membership")
    op.drop_table("membership")
    op.drop_table("draw")
    op.drop_table("person")
