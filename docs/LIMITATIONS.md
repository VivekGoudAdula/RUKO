# RUKO — Known Limitations

## Current Prototype Limitations (Module 00)

### Not Implemented
- Voice calling and WebRTC communication (Module 03).
- Audio capture and processing (Module 04).
- Speech-to-text transcription (Module 04).
- Voice activity detection (Module 04).
- Psychological coercion detection (Module 05).
- Spoken intervention (Module 06).
- Guardian alerts and dashboard (Module 07).
- AI-assisted call handling (Module 08).
- Incident reporting and PDF generation (Module 09).
- Evaluation laboratory and benchmarks (Module 10).
- User authentication and sessions (Module 02).
- Persistent database (Module 02).
- Localization and multilingual UI (Module 01).

### Calling Environment
- RUKO cannot intercept arbitrary native cellular calls.
- The prototype operates in a controlled browser WebRTC environment only.
- Native Android call screening is a future enhancement, not part of this prototype.

### Language Support
- Multilingual transcription is not yet implemented.
- The current UI is English-only.
- Regional language support will be added in Modules 04 and 01.

### Security
- No user authentication in Module 00.
- No session isolation between users in Module 00.
- No rate limiting on API endpoints in Module 00.

### Deployment & Tooling
- No public production deployment has been made.
- No TLS termination is configured in Docker Compose.
- The Docker Compose file is intended for local and hackathon demonstration use.
- `uvx pip-audit --no-deps -r backend/requirements.txt` reports 14 known vulnerabilities in `starlette==0.41.3` (transitive from `fastapi==0.115.6`, fixed in `0.47.2`–`1.3.1`). Must be remediated via compatible FastAPI/Starlette upgrade before public deployment.
- `npm audit` reports 2 moderate runtime advisories on `react-router-dom` (fix requires breaking upgrade to v7) and 6 dev-only advisories under `vitest`/`vite`/`esbuild`/`tinypool`.
- Regional-language UI translations (`hi-IN`, `te-IN`, `ta-IN`, `bn-IN`) require formal native-speaker review before real-world safety-critical deployment.
- Manual screen-reader walkthroughs (NVDA/JAWS/TalkBack) have not yet been performed.

---

## Permanent Limitations

These limitations are by design and are not planned to be removed:

- **No voice cloning.** RUKO will not clone or mimic a person's voice.
- **No automatic police dispatch.** This requires authorized integrations that do not exist.
- **No definitive fraud classification.** RUKO produces risk assessments, not criminal determinations.
- **No interception of encrypted calls.** RUKO cannot decrypt end-to-end encrypted telephone calls.
- **No real-time language translation.** RUKO transcribes; it does not translate.

---

## Competitor and Comparison Limitations

RUKO makes no claims about:
- Comparison to other fraud detection systems.
- Market share or adoption statistics.
- Accuracy percentages without reproducible benchmark evidence.
- Being the first system of its kind.

All performance claims in future modules must be backed by reproducible evaluation results from Module 10.
