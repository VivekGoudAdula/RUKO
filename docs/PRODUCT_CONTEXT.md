# RUKO — Product Context

## Project Identity

- **Product name:** RUKO
- **Positioning:** Real-time Voice Defence for Bharat
- **Tagline:** When scams attack through voice, defence should speak back.
- **Competition:** Scaler × Wispr — India Runs on Voice
- **Stage:** Round 2
- **Theme:** Everyday Access
- **Submission target:** 29 November 2026

---

## Problem Statement

India faces a serious and growing crisis of digital arrest scams, authority impersonation, banking fraud, relative impersonation and coercive telephone manipulation.

Scammers impersonate government officials, police officers, bank representatives and family members. They exploit psychological pressure tactics:
- **Fear:** Threats of arrest, legal action or financial penalty.
- **Urgency:** Demands for immediate action without time to think.
- **Secrecy:** Instructions to tell no one, isolating victims from support.
- **Isolation:** Keeping victims on the call and away from family.
- **Financial pressure:** Demands for immediate wire transfers or gift cards.

Traditional spam detection systems focus on caller reputation databases. Existing conversational tools primarily classify conversations and display visual warnings — often too late, and inaccessible to elderly users who may not check their screen during a call.

---

## Target Users

### Primary Users
- Elderly Indians (60+) with limited digital literacy.
- Individuals from rural and semi-urban India.
- People who primarily communicate in regional languages.
- Individuals who may be isolated from immediate family support.

### Secondary Users
- Adult children and family members acting as guardians.
- Caregivers responsible for digitally vulnerable individuals.

---

## India-First Language Requirements

The eventual product must support:
- English
- Hindi
- Telugu
- Tamil
- Bengali
- Mixed-language conversations (Hinglish, Telugu-English, etc.)

The architecture must be designed for future expansion to additional Indian languages without structural changes.

---

## Product Vision

RUKO is a real-time voice-first protection and intervention platform. Its complete workflow:

**Detect → Intervene → Protect → Connect → Verify → Resolve**

The eventual application will:
1. Identify unfamiliar callers within a supported calling environment.
2. Offer the user the option to activate voice protection.
3. Monitor authorized audio conversations in real time.
4. Transcribe regional-language and mixed-language speech.
5. Identify patterns of psychological coercion.
6. Evaluate conversation risk over time.
7. Deliver spoken warnings in the user's preferred language.
8. Offer authorized AI-assisted call handling.
9. Alert trusted family members in real time.
10. Track guardian acknowledgement and response.
11. Guide independent caller verification.
12. Assist with cybercrime incident reporting.
13. Confirm whether the potential victim has reached safety.

---

## Intended User Experience

RUKO must feel:
- **Trustworthy:** Not alarming or paranoid. Calm, reassuring.
- **Accessible:** Appropriate for elderly users with limited digital experience.
- **Responsive:** Protection should activate and intervene quickly.
- **Non-intrusive:** Should not interfere with legitimate calls.
- **Transparent:** Always clear about what it is doing and why.

The visual design is light-themed, clean and calm. No cybersecurity hacker aesthetics.

---

## Competition Constraints

- Working prototype required.
- GitHub repository must be public at submission.
- `docker-compose.yml` must be included.
- Application must expose a working port through Docker Compose.
- Main screen must load without secret API keys.
- Application must start without a `.env` file.
- `.env.example` must document supported environment variables.
- Approximately 300+ lines of substantial original implementation.

---

## Safety Boundaries

- **No silent monitoring.** Audio processing requires explicit user authorization.
- **No personal voice cloning** in the Round 2 prototype.
- **No automatic police dispatch.** This requires authorized integrations that do not exist.
- **No definitive fraud classification.** Outputs are risk assessments, not proof of criminal identity.
- **No cellular interception.** The prototype operates in a controlled browser WebRTC environment.
- **No unnecessary data retention.** Audio and transcript retention must be explicitly controlled.

---

## Current Prototype Scope

Module 00 establishes the engineering foundation only. The prototype does not yet:
- Make or receive calls.
- Transcribe speech.
- Detect scam patterns.
- Alert family members.
- Intervene in calls.

These capabilities will be implemented in Modules 03–09.
