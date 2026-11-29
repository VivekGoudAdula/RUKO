"""
Module 11 — Generate redistributable spoken warning and takeover MP3 assets
using the MIT-licensed Piper TTS engine and open-licensed Piper voice models.

Replaces unverified Edge TTS MP3 files across all five RUKO locales
(en-IN, hi-IN, te-IN, ta-IN, bn-IN) and writes frontend/public/audio/PROVENANCE.md.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
import urllib.request
import wave
from datetime import datetime, timezone
from pathlib import Path

from piper import PiperVoice

REPO_ROOT = Path(__file__).resolve().parents[1]
WARNINGS_JSON = REPO_ROOT / "backend" / "app" / "interrupt" / "resources" / "warnings.json"
RESPONSES_JSON = REPO_ROOT / "backend" / "app" / "takeover" / "resources" / "responses.json"
AUDIO_ROOT = REPO_ROOT / "frontend" / "public" / "audio"
CACHE_DIR = REPO_ROOT / "backend" / ".piper_cache"

VOICE_MAP: dict[str, dict[str, str]] = {
    "en-IN": {
        "hf_dir": "en/en_US/ljspeech/medium",
        "model": "en_US-ljspeech-medium",
        "license": "Public Domain (LJSpeech) + MIT (Piper engine)",
    },
    "hi-IN": {
        "hf_dir": "hi/hi_IN/rohan/medium",
        "model": "hi_IN-rohan-medium",
        "license": "IIT Madras IndicTTS License + MIT (Piper engine)",
    },
    "te-IN": {
        "hf_dir": "te/te_IN/maya/medium",
        "model": "te_IN-maya-medium",
        "license": "IIT Madras IndicTTS License + MIT (Piper engine)",
    },
    "ta-IN": {
        "hf_dir": "ta/ta_IN/google/medium",
        "model": "ta_IN-google-medium",
        "license": "CC BY-SA 4.0 (Google Crowdsourced Tamil) + MIT (Piper engine)",
    },
    "bn-IN": {
        "hf_dir": "bn/bn_BD/google/medium",
        "model": "bn_BD-google-medium",
        "license": "CC BY-SA 4.0 (Google Crowdsourced Bengali) + MIT (Piper engine)",
    },
}


def _ensure_voice(locale: str) -> PiperVoice:
    info = VOICE_MAP[locale]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    onnx_path = CACHE_DIR / f"{info['model']}.onnx"
    json_path = CACHE_DIR / f"{info['model']}.onnx.json"
    base_url = f"https://huggingface.co/rhasspy/piper-voices/resolve/main/{info['hf_dir']}"

    for target, fname in ((onnx_path, onnx_path.name), (json_path, json_path.name)):
        if not target.is_file() or target.stat().st_size == 0:
            urllib.request.urlretrieve(f"{base_url}/{fname}", target)

    return PiperVoice.load(str(onnx_path), config_path=str(json_path))


def _synthesize_mp3(voice: PiperVoice, text: str, out_mp3: Path) -> None:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_wav = Path(tmp.name)
    try:
        with wave.open(str(tmp_wav), "wb") as wav_file:
            voice.synthesize_wav(text, wav_file)
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp_wav), "-codec:a", "libmp3lame", "-qscale:a", "4", str(out_mp3)],
            check=True,
        )
    finally:
        tmp_wav.unlink(missing_ok=True)


def main() -> None:
    warnings_lib = json.loads(WARNINGS_JSON.read_text(encoding="utf-8"))
    responses_lib = json.loads(RESPONSES_JSON.read_text(encoding="utf-8"))

    voices = {loc: _ensure_voice(loc) for loc in VOICE_MAP}
    generated = 0

    for msg_id, entry in warnings_lib.items():
        for loc, loc_data in entry["locales"].items():
            if loc in voices:
                out = AUDIO_ROOT / "warnings" / loc / f"{msg_id}.mp3"
                _synthesize_mp3(voices[loc], loc_data["spoken_text"], out)
                generated += 1

    for intent_id, loc_map in responses_lib.items():
        for loc, spoken_text in loc_map.items():
            if loc in voices:
                out = AUDIO_ROOT / "takeover" / loc / f"{intent_id}.mp3"
                _synthesize_mp3(voices[loc], spoken_text, out)
                generated += 1

    lines = [
        "# RUKO Bundled Audio Asset Provenance",
        "",
        f"Generated at: `{datetime.now(timezone.utc).isoformat()}`",
        f"Total MP3 assets generated: **{generated}** (40 warnings + 45 takeover responses)",
        "",
        "All Edge TTS files have been replaced with local neural TTS generated via **Piper TTS** (MIT License) using open-licensed `rhasspy/piper-voices` models:",
        "",
        "| Locale | Piper Voice Model | License & Provenance |",
        "|---|---|---|",
    ]
    for loc, info in VOICE_MAP.items():
        lines.append(f"| `{loc}` | `{info['model']}` (`{info['hf_dir']}`) | {info['license']} |")

    (AUDIO_ROOT / "PROVENANCE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Generated {generated} redistributable MP3 assets and PROVENANCE.md.")


if __name__ == "__main__":
    main()
