# RUKO Bundled Audio Asset Provenance

- **Previous Edge TTS assets (85 MP3s):** Removed due to unresolved commercial/redistribution rights.
- **Current bundled assets (19 `en-IN` MP3s):**
  - `frontend/public/audio/warnings/en-IN/*.mp3` (10 warning messages)
  - `frontend/public/audio/takeover/en-IN/*.mp3` (9 takeover responses)
  - **Generator:** Local Windows `System.Speech.Synthesis.SpeechSynthesizer` + `ffmpeg` (`libmp3lame`).
  - **Scope & limitation:** Suitable for local/hackathon demonstration. Regional `.mp3` assets (`hi-IN`, `te-IN`, `ta-IN`, `bn-IN`) are omitted rather than shipping unverified Edge TTS files; local warnings in those languages use browser `speechSynthesis`, and outgoing WebRTC takeover falls back to `en-IN` MP3 audio. Original consented human recordings or cleared commercial TTS voices are recommended before public commercial distribution.
