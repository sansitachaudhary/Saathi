import logging
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Iterator, Optional

import httpx

from app.config import settings

log = logging.getLogger("saathi.whatsapp")
BASE = f"https://graph.facebook.com/{settings.graph_api_version}"

# In dry-run mode, outgoing messages are stored here (useful for tests)
OUTBOX: list[dict] = []

# Demo Mode: replies to the current request are collected here instead of being sent.
_captured: ContextVar[Optional[list[dict]]] = ContextVar("captured_replies", default=None)


@contextmanager
def capture_replies() -> Iterator[list[dict]]:
    """Collect this request's replies. Nothing inside the block reaches WhatsApp."""
    sent: list[dict] = []
    token = _captured.set(sent)
    try:
        yield sent
    finally:
        _captured.reset(token)


def is_capturing() -> bool:
    return _captured.get() is not None


async def send_text(to: str, body: str) -> dict:
    sent = _captured.get()
    if sent is not None:
        sent.append({"body": body})
        return {"captured": True}

    if settings.dry_run:
        OUTBOX.append({"to": to, "body": body})
        log.warning("[DRY RUN] to=%s body=%s", to, body)
        return {"dry_run": True}

    url = f"{BASE}/{settings.whatsapp_phone_number_id}/messages"
    headers = {"Authorization": f"Bearer {settings.whatsapp_token}"}
    data = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": body},
    }
    async with httpx.AsyncClient() as client:
        r = await client.post(url, json=data, headers=headers)
        r.raise_for_status()
        return r.json()


async def upload_media(audio_bytes: bytes, mime_type: str = "audio/ogg") -> str:
    url = f"{BASE}/{settings.whatsapp_phone_number_id}/media"
    headers = {"Authorization": f"Bearer {settings.whatsapp_token}"}
    files = {"file": ("reply.ogg", audio_bytes, mime_type)}
    data = {"messaging_product": "whatsapp", "type": mime_type}
    async with httpx.AsyncClient() as client:
        r = await client.post(url, headers=headers, data=data, files=files)
        r.raise_for_status()
        return r.json()["id"]


async def send_audio(to: str, audio_bytes: bytes, mime_type: str = "audio/ogg") -> dict:
    sent = _captured.get()
    if sent is not None:
        sent.append({"audio": audio_bytes, "mime_type": mime_type})
        return {"captured": True}

    if settings.dry_run:
        OUTBOX.append({"to": to, "type": "audio", "size": len(audio_bytes)})
        log.warning("[DRY RUN] audio to=%s size=%d bytes", to, len(audio_bytes))
        return {"dry_run": True}

    media_id = await upload_media(audio_bytes, mime_type)
    url = f"{BASE}/{settings.whatsapp_phone_number_id}/messages"
    headers = {"Authorization": f"Bearer {settings.whatsapp_token}"}
    data = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "audio",
        "audio": {"id": media_id},
    }
    async with httpx.AsyncClient() as client:
        r = await client.post(url, json=data, headers=headers)
        r.raise_for_status()
        return r.json()


async def send_buttons(to: str, body: str, titles: list[str]) -> dict:
    sent = _captured.get()
    if sent is not None:
        sent.append({"body": body, "buttons": titles})
        return {"captured": True}

    if settings.dry_run:
        OUTBOX.append({"to": to, "body": body, "buttons": titles})
        log.warning("[DRY RUN] to=%s body=%s buttons=%s", to, body, titles)
        return {"dry_run": True}

    url = f"{BASE}/{settings.whatsapp_phone_number_id}/messages"
    headers = {"Authorization": f"Bearer {settings.whatsapp_token}"}
    buttons = [{"type": "reply", "reply": {"id": t.lower(), "title": t}} for t in titles]
    data = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "interactive",
        "interactive": {"type": "button", "body": {"text": body}, "action": {"buttons": buttons}},
    }
    async with httpx.AsyncClient() as client:
        r = await client.post(url, json=data, headers=headers)
        r.raise_for_status()
        return r.json()


async def send_document(
    to: str,
    filename: str,
    content: bytes,
) -> dict:

    sent = _captured.get()

    if sent is not None:
        import base64

        sent.append({
            "body": "Your PDF is ready.",
            "filename": filename,
            "pdf_base64": base64.b64encode(content).decode("ascii"),
        })

        return {"captured": True}

    if settings.dry_run:

        OUTBOX.append({
            "to": to,
            "type": "document",
            "filename": filename,
            "size": len(content),
        })

        return {"dry_run": True}

    headers = {
        "Authorization": f"Bearer {settings.whatsapp_token}"
    }

    url = f"{BASE}/{settings.whatsapp_phone_number_id}"

    async with httpx.AsyncClient(timeout=30) as client:

        upload = await client.post(
            f"{url}/media",
            headers=headers,
            files={
                "file": (filename, content, "application/pdf")
            },
            data={
                "messaging_product": "whatsapp",
                "type": "application/pdf",
            },
        )

        upload.raise_for_status()

        response = await client.post(
            f"{url}/messages",
            headers=headers,
            json={
                "messaging_product": "whatsapp",
                "to": to,
                "type": "document",
                "document": {
                    "id": upload.json()["id"],
                    "filename": filename,
                },
            },
        )

        response.raise_for_status()

        return response.json()