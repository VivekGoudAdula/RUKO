# RUKO — Known Limitations

## Current Prototype Limitations (Module 02)

### Not Implemented
- Voice calling and WebRTC communication (Module 03).
- Audio capture and processing (Module 04).
- Speech-to-text transcription (Module 04).
- Voice activity detection (Module 04).
- Psychological coercion detection (Module 05).
- Spoken intervention (Module 06).
- Automated guardian risk alerts and live monitoring (Module 07).
- AI-assisted call handling (Module 08).
- Incident reporting and PDF generation (Module 09).
- Evaluation laboratory and benchmarks (Module 10).

### Calling Environment
- RUKO cannot intercept arbitrary native cellular calls.
- Future voice protection operates in a controlled browser WebRTC environment only.
- Native Android call screening is a future enhancement, not part of this prototype.

### Language Support
- Multilingual transcription is not yet implemented (Module 04).
- 5-locale UI localization (`en-IN`, `hi-IN`, `te-IN`, `ta-IN`, `bn-IN`) is implemented for Modules 01–02.

### Security & Privacy
- Trusted-contact phone matching uses keyed HMAC-SHA256 fingerprints (`••••••3210` display). Because caller ID can be spoofed by scammers, future modules will never treat a matching number as sole proof of identity.
- In-memory rate limiting resets on process restart (single-instance prototype).

### Deployment & Tooling
- No public production deployment has been made.
- No TLS termination is configured in Docker Compose (`RUKO_COOKIE_SECURE=true` is enforced when `RUKO_MODE=production`).
- The Docker Compose file is intended for local and hackathon demonstration use.
- `uvx pip-audit --no-deps -r backend/requirements.txt` reports 0 known vulnerabilities (`fastapi==0.165.0`, `starlette==1.10.0`).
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
