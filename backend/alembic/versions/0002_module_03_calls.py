"""Initial Module 03 schema: call metadata table.

Revision ID: 0002_module_03_calls
Revises: 0001_module_02_init
Create Date: 2026-11-28
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002_module_03_calls"
down_revision = "0001_module_02_init"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "calls",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "caller_user_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "recipient_user_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "protection_session_id",
            sa.String(length=36),
            sa.ForeignKey("protection_sessions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("screening_status", sa.String(length=32), nullable=False),
        sa.Column("matched_contact_name", sa.String(length=120), nullable=True),
        sa.Column("matched_contact_relationship", sa.String(length=64), nullable=True),
        sa.Column("caller_phone_last_four", sa.String(length=4), nullable=True),
        sa.Column("protection_requested", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_calls_caller_user_id", "calls", ["caller_user_id"])
    op.create_index("ix_calls_recipient_user_id", "calls", ["recipient_user_id"])
    op.create_index("ix_calls_protection_session_id", "calls", ["protection_session_id"])
    op.create_index("ix_calls_status", "calls", ["status"])


def downgrade() -> None:
    op.drop_index("ix_calls_status", table_name="calls")
    op.drop_index("ix_calls_protection_session_id", table_name="calls")
    op.drop_index("ix_calls_recipient_user_id", table_name="calls")
    op.drop_index("ix_calls_caller_user_id", table_name="calls")
    op.drop_table("calls")
