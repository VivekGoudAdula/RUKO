"""Generate genuine bundled takeover assistant response MP3 assets for all 5 languages."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parents[1]
RESPONSES_JSON = ROOT / "backend" / "app" / "takeover" / "resources" / "responses.json"
OUT_DIR = ROOT / "frontend" / "public" / "audio" / "takeover"

VOICES = {
    "en-IN": "en-IN-NeerjaNeural",
    "hi-IN": "hi-IN-SwaraNeural",
    "te-IN": "te-IN-ShrutiNeural",
    "ta-IN": "ta-IN-PallaviNeural",
    "bn-IN": "bn-IN-TanishaaNeural",
}


async def _synth_one(text: str, voice: str, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    comm = edge_tts.Communicate(text=text, voice=voice, rate="-4%")
    await comm.save(str(out_path))


async def main() -> None:
    with RESPONSES_JSON.open("r", encoding="utf-8") as fh:
        library = json.load(fh)

    tasks = []
    for intent_id, locales in library.items():
        for loc, voice in VOICES.items():
            text = locales[loc]
            out_path = OUT_DIR / loc / f"{intent_id}.mp3"
            tasks.append(_synth_one(text, voice, out_path))

    for i in range(0, len(tasks), 5):
        await asyncio.gather(*tasks[i : i + 5])

    total = sum(1 for _ in OUT_DIR.rglob("*.mp3"))
    print(f"Generated {total} takeover audio MP3 files under {OUT_DIR}")


if __name__ == "__main__":
    asyncio.run(main())
