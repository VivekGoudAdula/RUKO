# RUKO Rescue (Module 09) — Incident Reporting & PDF Export

## 1. Incident Lifecycle & Consent Policy
- `incidents`, `incident_evidence`, and `incident_reports` (`0004_module_09_rescue`) manage draft -> review_required -> reviewed -> exported -> archived states.
- `evidence_collector.py` collects bounded, server-redacted observations ONLY while `incident_evidence_retention` consent is active. Revoking `incident_evidence_retention` immediately purges buffered and persisted evidence (`purge_evidence_for_elder`).
- Any edit to report details or complaint narrative invalidates prior review approval (`review_status = "draft"`) until re-confirmed.

## 2. Sensitive-Data Redaction & Limitations
- `redaction.py` normalizes Indic digits (Devanagari, Bengali, Tamil, Telugu) and masks contextual OTPs, PINs, CVVs, passwords, Aadhaar-like numbers, payment cards, bank account numbers, Indian mobile numbers, and UPI IDs while preserving confirmed financial amounts (e.g., `50000 rupees`).
- Redaction is applied both at collection time and server-side on every save and PDF export. Automated redaction cannot guarantee catching every arbitrary sensitive string; users review all drafts before exporting.

## 3. Complaint Generation, PDF Export & Official Guidance
- `complaint_generator.py` produces an editable, factual first-person draft without external LLMs, keeping unknown financial loss explicitly `"Unknown"` (never defaulting to zero).
- `pdf_service.py` generates an A4 ReportLab PDF (`application/pdf`, `Cache-Control: no-store, private`) with escaped markup, page numbers, redacted evidence, chronology, and Government of India reporting channels (`1930` and `https://www.cybercrime.gov.in/`).
- **Important:** Exporting a PDF or clicking reporting links does not automatically submit an official police/cybercrime complaint.
