"""Try real voice notes and bill photos: shows what Saathi hears and would reply.
Nothing is saved to the ledger and nothing is sent. Uses the keys in apps/bot-api/.env.

    python scripts/try_samples.py "C:/path/to/folder"            every sample in a folder
    python scripts/try_samples.py "C:/path/to/note.ogg"          one file
    python scripts/try_samples.py "C:/path/to/folder" --speak    also save spoken replies
"""
import asyncio
import logging
import os
import sys
import time
from pathlib import Path

BOT = Path(__file__).resolve().parents[1]

AUDIO = {".ogg": "audio/ogg", ".opus": "audio/ogg", ".mp3": "audio/mpeg", ".m4a": "audio/mp4",
         ".mp4": "audio/mp4", ".aac": "audio/aac", ".amr": "audio/amr", ".wav": "audio/wav",
         ".webm": "audio/webm"}
PHOTO = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
         ".heic": "image/heic"}


def show(label: str, value: str) -> None:
    print(f"  {label:11}{value}", flush=True)


def show_entries(u) -> None:
    for t in u.transactions:
        parts = [t.type, t.item, f"qty {t.quantity:g}" if t.quantity else "",
                 f"Rs {t.amount:g}" if t.amount else "no amount yet", t.date or ""]
        show("Understood", " | ".join(p for p in parts if p))
    if not u.transactions:
        show("Understood", f"{u.intent} (no entry)")


async def try_voice(ai, audio: bytes, mime: str) -> str:
    from app.services.confirmation import parse_confirmation
    from app.services.scheme_navigator import is_scheme_intent

    try:
        text = await ai.transcribe(audio, mime)
    except ai.NoSpeech:
        show("Heard", "(no speech)")
        return ai.UNCLEAR_REPLY
    show("Heard", text)

    answer = parse_confirmation(text)
    if answer:
        show("Understood", f'"{answer}" to the entry read back before')
        return ""
    if is_scheme_intent(text):
        show("Understood", "question about government schemes")
        return ""
    u = await ai.understand(text, "sample")
    show_entries(u)
    return u.reply


async def try_photo(ai, image: bytes, mime: str) -> str:
    u = await ai.read_bill(image, mime, "sample")
    show_entries(u)
    return u.reply


async def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--speak"]
    speak = "--speak" in sys.argv
    if len(args) != 1:
        print(__doc__)
        return 1
    given = Path(args[0]).expanduser().resolve()
    if not given.exists():
        print(f"Not found: {given}")
        return 1
    files = [given] if given.is_file() else sorted(
        f for f in given.iterdir() if f.suffix.lower() in AUDIO | PHOTO)
    if not files:
        print(f"No voice notes or photos in {given}")
        return 1

    # The bot reads .env from the folder it runs in.
    os.chdir(BOT)
    sys.path[:0] = [str(BOT), str(BOT.parents[1])]
    from app.config import settings
    from app.services import interfaces as ai
    if not settings.use_real_ai:
        print("USE_REAL_AI=true is missing from apps/bot-api/.env")
        return 1

    failed = 0
    for n, f in enumerate(files, 1):
        print(f"\n[{n}/{len(files)}] {f.name}")
        ext, start = f.suffix.lower(), time.time()
        try:
            if ext in AUDIO:
                reply = await try_voice(ai, f.read_bytes(), AUDIO[ext])
            elif ext in PHOTO:
                reply = await try_photo(ai, f.read_bytes(), PHOTO[ext])
            else:
                show("Skipped", "not a voice note or photo")
                continue
            if reply:
                show("Reply", reply)
            show("Time", f"{time.time() - start:.1f}s")
            if speak and reply:
                sound, _ = await ai.synthesize(reply)
                out = f.parent / "replies" / f"{f.name}.mp3"
                out.parent.mkdir(exist_ok=True)
                out.write_bytes(sound)
                show("Spoken", str(out))
        except Exception as e:
            failed += 1
            show("ERROR", str(e)[:300])
    print(f"\nDone: {len(files)} samples, {failed} errors. Nothing was saved to the ledger.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.CRITICAL)
    sys.exit(asyncio.run(main()))
