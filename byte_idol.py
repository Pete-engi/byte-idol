"""Command line entry point for the local Byte Idol agent workflow."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
import wave

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "engine"))
from quickjob import plan, profiles


def main():
    voices = {s.split()[0].lower(): s for s in profiles}
    voices["instrumental"] = "Instrumental"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt")
    parser.add_argument("--voice", type=str.lower, choices=voices, default="reed")
    parser.add_argument("--seconds", type=int, default=45)
    parser.add_argument("--versions", type=int, choices=(1, 2, 3), default=1)
    parser.add_argument("--lyrics", type=Path, help="UTF-8 lyric sheet with bracketed section names")
    parser.add_argument("--output", type=Path, default=Path.home() / "Music" / "Byte Idol")
    parser.add_argument("--plan", action="store_true", help="Preview settings without rendering")
    parser.add_argument("--desktop", action="store_true", help="Reuse the local Windows app runtime and models")
    args = parser.parse_args()
    try:
        job = plan(args.prompt, voices[args.voice], args.seconds, args.versions)
    except ValueError as exc:
        parser.error(str(exc))
    lyrics = None
    if args.lyrics:
        if not job["singer"]:
            parser.error("Reviewed lyrics need a vocal style.")
        try:
            lyrics = args.lyrics.read_text(encoding="utf-8-sig").strip()
        except (OSError, UnicodeError) as exc:
            parser.error(str(exc))
        if not lyrics.startswith("[") or not any(s.strip() and not s.strip().startswith("[") for s in lyrics.splitlines()):
            parser.error("Start with [Verse] or [Chorus] and put each sung line below its label.")
    if args.plan:
        print(json.dumps({key: job[key] for key in ("style", "singer", "bpm", "seconds", "key", "takes")}))
        return
    engine = ROOT / "engine"
    python = ROOT / ".venv/Scripts/python.exe"
    if args.desktop:
        app = Path(os.environ["LOCALAPPDATA"]) / "ByteIdol/App-1.0"
        engine = app / "engine"
        python = app / "runtime/cpython-3.11.18-windows-x86_64-none/python.exe"
    if not python.is_file() or not (engine / "models/ace/model_index.json").is_file():
        parser.error("Missing Byte Idol runtime or models. Run setup-agent.ps1 or select an installed --desktop runtime.")
    if lyrics and not (engine / "phrasing.py").exists():
        parser.error("This desktop build predates reviewed lyrics. Use the repository runtime.")
    batch = args.output.resolve() / uuid.uuid4().hex[:12]
    batch.mkdir(parents=True)
    tracks = []
    for i in range(1, args.versions + 1):
        folder = batch / f"take-{i}"
        folder.mkdir()
        fields = dict(prompt=args.prompt, seconds=job["seconds"], voice=job["singer"] or "Instrumental",
                      action="new" if i == 1 else "take", source="take-1", group=batch.name, label=f"V{i}")
        if lyrics and i == 1:
            fields.update(action="reviewed", reviewed=lyrics)
        for name, value in fields.items():
            (folder / (name + ".txt")).write_text(str(value), encoding="utf8")
        print(f"Rendering {i} of {args.versions} in {folder}", file=sys.stderr, flush=True)
        subprocess.run([str(python), "-E", "-s", "-X", "utf8", str(engine / "create.py"),
                        str(folder)], check=True, cwd=engine, stdout=sys.stderr)
        track = {ext: str(folder / ("song." + ext)) for ext in ("wav", "mp3")}
        with wave.open(track["wav"]) as audio:
            if audio.getnchannels() != 2 or abs(audio.getnframes()/audio.getframerate()-job["seconds"]) > .1:
                raise RuntimeError("Unexpected audio format or length")
        if not (folder / "complete").exists() or Path(track["mp3"]).stat().st_size < 1024:
            raise RuntimeError("Incomplete audio export")
        if (folder / "lyrics.txt").exists():
            track["lyrics"] = str(folder / "lyrics.txt")
        if (folder / "check.json").exists():
            track["lyric_check"] = str(folder / "check.json")
        if (folder / "review.txt").exists():
            track["review"] = (folder / "review.txt").read_text(encoding="utf8")
        tracks.append(track)
    print(json.dumps({"tracks": tracks}))


if __name__ == "__main__":
    main()
