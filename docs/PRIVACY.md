# RUKO — Privacy Commitments

## Overview

RUKO processes sensitive audio and conversation data. This document describes the privacy commitments that govern its design and implementation.

---

## Architectural Commitments

### Audio Processing
- Audio processing requires explicit, informed user authorization before activation.
- No silent audio monitoring. The user must actively choose to enable protection.
- Audio is processed locally where possible to minimize exposure.
- Audio streams are not retained beyond the active session unless explicitly requested by the user.

### Transcripts
- Private conversation transcripts are never logged to system logs.
- Transcripts are not shared with third parties without explicit user consent.
- Future transcript retention must be explicitly controlled and time-limited.

### Personal Data
- No unnecessary personal data is collected.
- Caller identities are not permanently stored without user consent.
- Phone numbers are not logged in raw form.

### Guardian Access
- Guardian access to alerts and session data is permission-scoped.
- A person becomes a guardian only through explicit pairing and consent.
- Guardians cannot access historical data beyond what has been explicitly shared.

### Credentials and Secrets
- API keys, authentication tokens and credentials are never logged.
- Server-side secrets are never exposed through API responses.
- No real credentials are committed to the repository.

---

## Fraud Assessment Boundaries

- **Unknown callers are not automatically criminals.** RUKO assesses risk; it does not prove identity.
- **Scam-risk assessments are probability estimates**, not definitive proof of fraud.
- All risk outputs must be communicated with appropriate uncertainty.
- RUKO does not make accusations — it raises flags and provides information.

---

## Prototype Scope Limitations

The Round 2 prototype excludes:
- **Personal voice cloning.** Not implemented.
- **Automatic police dispatch.** Not implemented. Would require authorized integration.
- **Cellular call interception.** Not possible. The prototype operates in a controlled browser WebRTC environment.
- **Persistent audio recording by default.** Not implemented.

---

## Distinction: Commitments vs. Implemented Features

The commitments in this document describe architectural design decisions and future implementation requirements. They do not describe features that are already implemented in Module 00.

As each module is implemented, the specific privacy controls relevant to that module will be documented in its module acceptance report.
