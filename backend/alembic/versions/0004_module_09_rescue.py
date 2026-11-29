"""Module 09 — Incident reporting, redacted evidence, and user-reviewed reports."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_module_09_rescue"
down_revision = "0003_module_07_guardian"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "incidents",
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
            unique=True,
        ),
        sa.Column("call_id", sa.String(length=36), nullable=True),
        sa.Column("incident_category", sa.String(length=64), nullable=False),
        sa.Column("peak_risk_score", sa.Integer(), nullable=False),
        sa.Column("peak_risk_level", sa.String(length=24), nullable=False),
        sa.Column("source_mode", sa.String(length=24), nullable=False),
        sa.Column("lifecycle_state", sa.String(length=24), nullable=False),
        sa.Column("signal_codes", sa.JSON(), nullable=False),
        sa.Column("protective_actions", sa.JSON(), nullable=False),
        sa.Column("caller_identity_verified", sa.Boolean(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_incidents_elder_id", "incidents", ["elder_id"])

    op.create_table(
        "incident_evidence",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "incident_id",
            sa.String(length=36),
            sa.ForeignKey("incidents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("source_event_id", sa.String(length=64), nullable=False),
        sa.Column("evidence_type", sa.String(length=32), nullable=False),
        sa.Column("redacted_content", sa.Text(), nullable=False),
        sa.Column("signal_category", sa.String(length=64), nullable=False),
        sa.Column("speaker_attribution", sa.String(length=24), nullable=False),
        sa.Column("recognition_uncertainty", sa.String(length=32), nullable=False),
        sa.Column("included", sa.Boolean(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_incident_evidence_incident_id", "incident_evidence", ["incident_id"])

    op.create_table(
        "incident_reports",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "incident_id",
            sa.String(length=36),
            sa.ForeignKey("incidents.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("complainant_name", sa.String(length=120), nullable=False),
        sa.Column("contact_details", sa.String(length=160), nullable=False),
        sa.Column("location_city_state", sa.String(length=120), nullable=False),
        sa.Column("caller_claimed_identity", sa.String(length=160), nullable=False),
        sa.Column("caller_phone_manual", sa.String(length=48), nullable=False),
        sa.Column("user_description", sa.Text(), nullable=False),
        sa.Column("money_requested", sa.String(length=24), nullable=False),
        sa.Column("money_transferred", sa.String(length=24), nullable=False),
        sa.Column("confirmed_loss_amount", sa.String(length=64), nullable=False),
        sa.Column("transaction_reference", sa.String(length=120), nullable=False),
        sa.Column("official_ack_number", sa.String(length=120), nullable=False),
        sa.Column("additional_notes", sa.Text(), nullable=False),
        sa.Column("complaint_narrative", sa.Text(), nullable=False),
        sa.Column("report_version", sa.Integer(), nullable=False),
        sa.Column("review_status", sa.String(length=24), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_exported_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("incident_reports")
    op.drop_table("incident_evidence")
    op.drop_table("incidents")
