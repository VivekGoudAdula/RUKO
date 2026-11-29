"""RUKO Rescue — Genuine server-side A4 PDF report generation via ReportLab."""

from __future__ import annotations

import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.database.models.incident import Incident, IncidentEvidence, IncidentReport
from app.rescue.config import DISCLAIMER_TEXT, OFFICIAL_HELPLINE, OFFICIAL_PORTAL_URL
from app.rescue.redaction import redact_sensitive_text
from app.utils.timestamps import utcnow


def _safe_para_text(value: str) -> str:
    """Redact sensitive data, escape XML markup, and preserve readable line breaks."""
    redacted = redact_sensitive_text(value)
    # Replace non-Latin-1 characters safely if standard Helvetica cannot render Indic glyphs,
    # while noting their presence honestly rather than silently corrupting output.
    safe_chars: list[str] = []
    has_non_latin = False
    for ch in redacted:
        if ord(ch) <= 255 or ch in "\n\r\t":
            safe_chars.append(ch)
        else:
            has_non_latin = True
            safe_chars.append("?")
    cleaned = "".join(safe_chars)
    if has_non_latin:
        cleaned += " [Regional script excerpt — view UTF-8 text in RUKO]"
    return escape(cleaned).replace("\n", "<br/>")


def _draw_page_number(canvas, doc) -> None:  # type: ignore[no-untyped-def]
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#475569"))
    canvas.drawRightString(A4[0] - 18 * mm, 12 * mm, f"RUKO Incident Draft — Page {doc.page}")
    canvas.restoreState()


def generate_incident_pdf_bytes(
    *,
    incident: Incident,
    report: IncidentReport,
    evidence_items: list[IncidentEvidence],
    chronology: list[dict[str, str]],
) -> bytes:
    """Render an A4 PDF incident report in memory using ReportLab."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title=f"RUKO Incident Draft {incident.id}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "RukoTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=16,
        textColor=colors.HexColor("#0F766E"),
        spaceAfter=4,
    )
    h2_style = ParagraphStyle(
        "RukoH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "RukoBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
    )

    story = [
        Paragraph("RUKO — Suspected Cyber Fraud Incident — User-Reviewed Draft", title_style),
        Paragraph(
            f"Incident Ref: {escape(incident.id)} | Generated: {utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}",
            body_style,
        ),
        Spacer(1, 6),
    ]

    info_rows = [
        ["Protection Session", incident.protection_session_id],
        ["Monitoring Source", incident.source_mode],
        ["Incident Date/Time", incident.started_at.strftime("%Y-%m-%d %H:%M:%S UTC")],
        ["Suspected Category", incident.incident_category.replace("_", " ")],
        ["Peak Heuristic Risk", f"{incident.peak_risk_score}/100 ({incident.peak_risk_level})"],
        [
            "Caller Identity Verified",
            "No (unverified)" if not incident.caller_identity_verified else "Yes",
        ],
        ["Review Status", f"{report.review_status} (v{report.report_version})"],
    ]
    tbl = Table(info_rows, colWidths=[48 * mm, 124 * mm])
    tbl.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F8FAFC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.extend([Paragraph("A. Incident Information", h2_style), tbl])

    story.append(Paragraph("B. User-Confirmed Details", h2_style))
    details_rows = [
        ["Complainant Name", report.complainant_name or "Not provided"],
        ["Contact Details", report.contact_details],
        ["City / State", report.location_city_state],
        ["Claimed Caller Identity", report.caller_claimed_identity],
        ["Caller Phone (Manual)", report.caller_phone_manual],
        ["Money Requested", report.money_requested],
        ["Money Transferred", report.money_transferred],
        ["Confirmed Loss Amount", report.confirmed_loss_amount],
        ["Transaction Reference", report.transaction_reference],
        ["Official Ack Number", report.official_ack_number],
    ]
    dtbl = Table(
        [[k, _safe_para_text(str(v))] for k, v in details_rows],
        colWidths=[48 * mm, 124 * mm],
    )
    dtbl.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(dtbl)

    story.append(Paragraph("C. Observed Warning Indicators & Protective Actions", h2_style))
    sig_text = ", ".join(incident.signal_codes) if incident.signal_codes else "None recorded"
    act_text = (
        "; ".join(incident.protective_actions)
        if incident.protective_actions
        else "Monitoring active"
    )
    story.append(Paragraph(f"<b>Detected Signals:</b> {_safe_para_text(sig_text)}", body_style))
    story.append(Paragraph(f"<b>Protective Actions:</b> {_safe_para_text(act_text)}", body_style))

    story.append(Paragraph("D. Chronological Timeline", h2_style))
    for item in chronology:
        story.append(
            Paragraph(
                f"• <b>{escape(item['timestamp'])}</b> — {_safe_para_text(item['event'])}",
                body_style,
            )
        )

    story.append(Paragraph("E. Selected Redacted Evidence", h2_style))
    included = [e for e in evidence_items if e.included]
    if not included:
        story.append(Paragraph("No transcript excerpts included.", body_style))
    else:
        for ev in included:
            story.append(
                Paragraph(
                    f"• [{escape(ev.evidence_type)} | {escape(ev.speaker_attribution)} | "
                    f"{escape(ev.signal_category)}] {_safe_para_text(ev.redacted_content)}",
                    body_style,
                )
            )

    story.append(Paragraph("F. Complaint Narrative", h2_style))
    story.append(Paragraph(_safe_para_text(report.complaint_narrative), body_style))

    story.append(Paragraph("G. Official Reporting Guidance & Disclaimer", h2_style))
    story.append(
        Paragraph(
            f"National Cyber Crime Helpline: <b>{OFFICIAL_HELPLINE}</b> | Portal: <b>{OFFICIAL_PORTAL_URL}</b>",
            body_style,
        )
    )
    story.append(Spacer(1, 4))
    story.append(Paragraph(_safe_para_text(DISCLAIMER_TEXT), body_style))

    doc.build(story, onFirstPage=_draw_page_number, onLaterPages=_draw_page_number)
    return buf.getvalue()
