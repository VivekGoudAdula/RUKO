"""RUKO Rescue — Official Government of India cybercrime reporting guidance."""

from __future__ import annotations

from app.rescue.config import DISCLAIMER_TEXT, OFFICIAL_HELPLINE, OFFICIAL_PORTAL_URL
from app.rescue.schemas import ReportingGuidanceResponse


def get_reporting_guidance() -> ReportingGuidanceResponse:
    return ReportingGuidanceResponse(
        helpline_number=OFFICIAL_HELPLINE,
        helpline_tel_uri=f"tel:{OFFICIAL_HELPLINE}",
        portal_url=OFFICIAL_PORTAL_URL,
        immediate_steps=[
            "Stop any further money transfer, UPI approval, or screen-sharing immediately.",
            "Contact your bank through an independently verified official number or branch.",
            "Call India's National Cyber Crime Helpline 1930 promptly for financial fraud.",
            "Submit an official complaint on https://www.cybercrime.gov.in/ if applicable.",
            "Keep transaction references, bank SMS alerts, and call details safely; contact a trusted family member.",
        ],
        disclaimer=DISCLAIMER_TEXT,
    )
