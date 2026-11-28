"""Generate genuine bundled spoken warning MP3 assets for all 5 RUKO languages."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parents[1]
WARNINGS_JSON = ROOT / "backend" / "app" / "interrupt" / "resources" / "warnings.json"
OUT_DIR = ROOT / "frontend" / "public" / "audio" / "warnings"

VOICES = {
    "en-IN": "en-IN-NeerjaNeural",
    "hi-IN": "hi-IN-SwaraNeural",
    "te-IN": "te-IN-ShrutiNeural",
    "ta-IN": "ta-IN-PallaviNeural",
    "bn-IN": "bn-IN-TanishaaNeural",
}

TARGET_MESSAGES = [
    "general_caution",
    "digital_arrest_warning",
    "credential_warning",
    "money_transfer_warning",
    "secrecy_warning",
    "relative_verification_warning",
    "remote_access_warning",
    "contact_family_recommendation",
]


async def _synth_one(text: str, voice: str, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    comm = edge_tts.Communicate(text=text, voice=voice, rate="-5%")
    await comm.save(str(out_path))


async def main() -> None:
    with WARNINGS_JSON.open("r", encoding="utf-8") as fh:
        library = json.load(fh)

    tasks = []
    for msg_id in TARGET_MESSAGES:
        locales = library[msg_id]["locales"]
        for loc, voice in VOICES.items():
            text = locales[loc]["spoken_text"]
            out_path = OUT_DIR / loc / f"{msg_id}.mp3"
            tasks.append(_synth_one(text, voice, out_path))

    # Run in bounded batches to avoid connection spikes.
    for i in range(0, len(tasks), 5):
        await asyncio.gather(*tasks[i : i + 5])

    total_files = sum(1 for _ in OUT_DIR.rglob("*.mp3"))
    print(f"Generated {total_files} warning audio MP3 files under {OUT_DIR}")


if __name__ == "__main__":
    asyncio.run(main())
