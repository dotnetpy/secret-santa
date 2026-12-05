"""Initial schema: participant, draw, assignment.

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
        "participant",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("username", sa.String(64), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("password_enc", sa.Text(), nullable=False),
        sa.Column("phone", sa.String(20), nullable=True),
        sa.Column("lang", sa.String(2), nullable=False, server_default="it"),
        sa.Column("wishlist", sa.String(500), nullable=False, server_default=""),
        sa.Column("wishlist_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revealed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_logins", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("lang IN ('it', 'pt', 'en')", name="participant_lang_check"),
    )
    op.create_table(
        "draw",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
    )
    # At most one active draw at a time.
    op.create_index("draw_single_active", "draw", ["is_active"], unique=True, postgresql_where=sa.text("is_active"))
    op.create_table(
        "assignment",
        sa.Column("draw_id", sa.Uuid(), sa.ForeignKey("draw.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("giver_id", sa.Uuid(), sa.ForeignKey("participant.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("receiver_id", sa.Uuid(), sa.ForeignKey("participant.id", ondelete="CASCADE"), nullable=False),
        sa.UniqueConstraint("draw_id", "receiver_id", name="assignment_draw_receiver_key"),
        sa.CheckConstraint("giver_id <> receiver_id", name="assignment_not_self"),
    )


def downgrade() -> None:
    op.drop_table("assignment")
    op.drop_index("draw_single_active", table_name="draw")
    op.drop_table("draw")
    op.drop_table("participant")
