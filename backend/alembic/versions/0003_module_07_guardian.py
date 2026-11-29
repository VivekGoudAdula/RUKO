"""Module 07 — Guardian alerts, deliveries, safety checks, and timeline events."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003_module_07_guardian"
down_revision = "0002_module_03_calls"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "guardian_alerts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "elder_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "protection_session_id",
            sa.String(length=36),
            sa.ForeignKey("protection_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("call_id", sa.String(length=36), nullable=True),
        sa.Column("source_assessment_id", sa.String(length=36), nullable=True),
        sa.Column("source_intervention_id", sa.String(length=36), nullable=True),
        sa.Column("trigger_type", sa.String(length=32), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("suspected_category", sa.String(length=64), nullable=False),
        sa.Column("safe_summary", sa.String(length=512), nullable=False),
        sa.Column("signal_codes", sa.JSON(), nullable=False),
        sa.Column("explanation_codes", sa.JSON(), nullable=False),
        sa.Column("dedup_key", sa.String(length=192), nullable=False),
        sa.Column("state", sa.String(length=24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_guardian_alerts_elder_id", "guardian_alerts", ["elder_id"])
    op.create_index(
        "ix_guardian_alerts_protection_session_id", "guardian_alerts", ["protection_session_id"]
    )
    op.create_index(
        "ix_guardian_alerts_session_dedup",
        "guardian_alerts",
        ["protection_session_id", "dedup_key"],
    )

    op.create_table(
        "guardian_alert_deliveries",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "alert_id",
            sa.String(length=36),
            sa.ForeignKey("guardian_alerts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "guardian_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("priority_rank", sa.Integer(), nullable=False),
        sa.Column("delivery_state", sa.String(length=24), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("alert_id", "guardian_id", name="uq_delivery_alert_guardian"),
    )
    op.create_index(
        "ix_guardian_alert_deliveries_alert_id", "guardian_alert_deliveries", ["alert_id"]
    )
    op.create_index(
        "ix_guardian_alert_deliveries_guardian_id", "guardian_alert_deliveries", ["guardian_id"]
    )

    op.create_table(
        "safety_checks",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "alert_id",
            sa.String(length=36),
            sa.ForeignKey("guardian_alerts.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "protection_session_id",
            sa.String(length=36),
            sa.ForeignKey("protection_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "requesting_guardian_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "elder_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("state", sa.String(length=32), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_safety_checks_alert_id", "safety_checks", ["alert_id"])
    op.create_index(
        "ix_safety_checks_protection_session_id", "safety_checks", ["protection_session_id"]
    )

    op.create_table(
        "guardian_timeline_events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "alert_id",
            sa.String(length=36),
            sa.ForeignKey("guardian_alerts.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "protection_session_id",
            sa.String(length=36),
            sa.ForeignKey("protection_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "elder_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("actor_user_id", sa.String(length=36), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("summary_code", sa.String(length=64), nullable=False),
        sa.Column("detail_code", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_guardian_timeline_events_alert_id", "guardian_timeline_events", ["alert_id"]
    )
    op.create_index(
        "ix_guardian_timeline_events_protection_session_id",
        "guardian_timeline_events",
        ["protection_session_id"],
    )


def downgrade() -> None:
    op.drop_table("guardian_timeline_events")
    op.drop_table("safety_checks")
    op.drop_table("guardian_alert_deliveries")
    op.drop_table("guardian_alerts")
