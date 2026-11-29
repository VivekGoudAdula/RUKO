"""Generate 17 en-IN warning and takeover MP3 assets via System.Speech + ffmpeg."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
WARNINGS_JSON = REPO_ROOT / "backend" / "app" / "interrupt" / "resources" / "warnings.json"
RESPONSES_JSON = REPO_ROOT / "backend" / "app" / "takeover" / "resources" / "responses.json"
AUDIO_ROOT = REPO_ROOT / "frontend" / "public" / "audio"


def main() -> None:
    w_lib = json.loads(WARNINGS_JSON.read_text(encoding="utf-8"))
    r_lib = json.loads(RESPONSES_JSON.read_text(encoding="utf-8"))
    items: list[tuple[Path, str]] = []
    for mid, entry in w_lib.items():
        items.append((AUDIO_ROOT / "warnings" / "en-IN" / f"{mid}.mp3", entry["locales"]["en-IN"]["spoken_text"]))
    for iid, lmap in r_lib.items():
        items.append((AUDIO_ROOT / "takeover" / "en-IN" / f"{iid}.mp3", lmap["en-IN"]))

    ps_lines = [
        "Add-Type -AssemblyName System.Speech",
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer",
        "$s.Rate = 0",
    ]
    tmp_wavs: list[tuple[Path, Path]] = []
    for out_mp3, text in items:
        out_mp3.parent.mkdir(parents=True, exist_ok=True)
        wav = out_mp3.with_suffix(".wav")
        tmp_wavs.append((wav, out_mp3))
        safe = text.replace("'", "''")
        ps_lines.append(f"$s.SetOutputToWaveFile('{wav}'); $s.Speak('{safe}'); $s.SetOutputToNull()")

    ps_file = REPO_ROOT / "backend" / "data" / "_gen_audio.ps1"
    ps_file.write_text("\n".join(ps_lines), encoding="utf-8")
    subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", str(ps_file)], check=True)
    ps_file.unlink(missing_ok=True)
    for wav, mp3 in tmp_wavs:
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-codec:a", "libmp3lame", "-qscale:a", "4", str(mp3)],
            check=True,
        )
        wav.unlink(missing_ok=True)
    print(f"Generated {len(tmp_wavs)} en-IN MP3 assets.")


if __name__ == "__main__":
    main()
