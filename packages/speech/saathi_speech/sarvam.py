"""Sarvam AI speech: voice note -> text (saaras) and reply text -> voice (bulbul).

API docs: https://docs.sarvam.ai/api-reference-docs/speech-to-text/transcribe
          https://docs.sarvam.ai/api-reference-docs/text-to-speech/convert
"""
import base64
import logging
import os
from dataclasses import dataclass
from typing import Optional

import httpx

log = logging.getLogger("saathi.speech")

BASE_URL = "https://api.sarvam.ai"
STT_MODEL = "saaras:v4"
TTS_MODEL = "bulbul:v3"
TTS_SPEAKER = "priya"          # a bulbul:v3 voice; speakers are model-specific
TTS_CHAR_LIMIT = 2500
# WhatsApp plays audio/mpeg; "opus" would show as a voice note but its container
# from Sarvam is not yet verified with WhatsApp, so mp3 is the safe default.
TTS_CODEC = "mp3"
TTS_MIME = {"mp3": "audio/mpeg", "opus": "audio/ogg", "wav": "audio/wav", "aac": "audio/aac"}

_EXT = {"audio/ogg": "ogg", "audio/opus": "opus", "audio/mpeg": "mp3", "audio/mp4": "m4a",
        "audio/aac": "aac", "audio/amr": "amr", "audio/wav": "wav", "audio/webm": "webm"}


class SpeechError(Exception):
    """Sarvam call failed (network, auth, quota, bad input)."""


class EmptyTranscript(SpeechError):
    """Audio was processed but no speech was heard. Ask her to say it again."""


@dataclass
class Transcript:
    text: str
    language_code: Optional[str]   # e.g. "hi-IN"; None if Sarvam couldn't tell


def _key(api_key: Optional[str]) -> str:
    key = api_key or os.environ.get("SARVAM_API_KEY", "")
    if not key:
        raise SpeechError("SARVAM_API_KEY is not set")
    return key


def _raise_for(r: httpx.Response, what: str) -> None:
    if r.is_success:
        return
    try:
        msg = r.json().get("error", {}).get("message", r.text)
    except ValueError:
        msg = r.text
    raise SpeechError(f"Sarvam {what} failed ({r.status_code}): {msg}")


async def transcribe(
    audio: bytes,
    mime_type: str = "audio/ogg",
    *,
    language_code: str = "unknown",
    api_key: Optional[str] = None,
    client: Optional[httpx.AsyncClient] = None,
) -> Transcript:
    """Speech to text. language_code "unknown" lets Sarvam detect it (Hindi, Bhojpuri-ish Hindi, etc.).

    Sarvam's REST endpoint is meant for clips under ~30 s; WhatsApp khata notes are short.
    """
    base_mime = (mime_type or "audio/ogg").split(";")[0].strip()
    filename = f"voice.{_EXT.get(base_mime, 'ogg')}"
    files = {"file": (filename, audio, base_mime)}
    data = {"model": STT_MODEL, "mode": "transcribe", "language_code": language_code}
    headers = {"api-subscription-key": _key(api_key)}

    try:
        async with _maybe_client(client) as c:
            r = await c.post(f"{BASE_URL}/speech-to-text", headers=headers, data=data, files=files)
    except httpx.HTTPError as e:
        raise SpeechError(f"Sarvam speech-to-text unreachable: {e}") from e
    _raise_for(r, "speech-to-text")

    body = r.json()
    text = (body.get("transcript") or "").strip()
    log.info("stt request_id=%s lang=%s chars=%d", body.get("request_id"), body.get("language_code"), len(text))
    if not text:
        raise EmptyTranscript("No speech recognised")
    return Transcript(text=text, language_code=body.get("language_code"))


async def synthesize(
    text: str,
    *,
    language_code: str = "hi-IN",
    speaker: str = TTS_SPEAKER,
    codec: str = TTS_CODEC,
    api_key: Optional[str] = None,
    client: Optional[httpx.AsyncClient] = None,
) -> tuple[bytes, str]:
    """Text to speech. Returns (audio bytes, mime type) ready for WhatsApp upload."""
    text = text.strip()
    if not text:
        raise SpeechError("Nothing to speak")
    if len(text) > TTS_CHAR_LIMIT:
        raise SpeechError(f"Reply too long for one TTS call ({len(text)} > {TTS_CHAR_LIMIT} chars)")

    payload = {
        "text": text,
        "language_code": language_code,
        "model": TTS_MODEL,
        "speaker": speaker,
        "output_audio_codec": codec,
        # opus only works at 8/16/24/48 kHz; 24 kHz is fine for every codec here.
        "speech_sample_rate": 24000,
    }
    headers = {"api-subscription-key": _key(api_key)}
    try:
        async with _maybe_client(client) as c:
            r = await c.post(f"{BASE_URL}/text-to-speech", headers=headers, json=payload)
    except httpx.HTTPError as e:
        raise SpeechError(f"Sarvam text-to-speech unreachable: {e}") from e
    _raise_for(r, "text-to-speech")

    audios = r.json().get("audios") or []
    if not audios:
        raise SpeechError("Sarvam text-to-speech returned no audio")
    audio = b"".join(base64.b64decode(a) for a in audios)
    return audio, TTS_MIME.get(codec, "application/octet-stream")


class _maybe_client:
    """Use the caller's client (tests, connection reuse) or open a short-lived one."""

    def __init__(self, client: Optional[httpx.AsyncClient]):
        self._given = client
        self._own: Optional[httpx.AsyncClient] = None

    async def __aenter__(self) -> httpx.AsyncClient:
        if self._given is not None:
            return self._given
        self._own = httpx.AsyncClient(timeout=httpx.Timeout(30.0))
        return self._own

    async def __aexit__(self, *exc) -> None:
        if self._own is not None:
            await self._own.aclose()
