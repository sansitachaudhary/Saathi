import logging

from app.schemas.messages import IncomingMessage
from app.services import interfaces as ai
<<<<<<< HEAD
from app.config import settings
from app.whatsapp.client import send_audio, send_text
=======
from app.services.scheme_flow import handle_scheme_flow
from app.whatsapp.client import send_text
>>>>>>> 14265c2 (Done)
from app.whatsapp.media import download_media

log = logging.getLogger("saathi.router")

FALLBACK_REPLY = "Kuch gadbad ho gayi, kripya dobara try karein."


async def handle_message(msg: IncomingMessage) -> None:
    """Entry point for every incoming WhatsApp message.

    Other roles plug in here:
      - Role 2: ai.transcribe, ai.understand, ai.synthesize
      - Role 3: ai.add_transaction
      - Role 4: scheme and mentor flows (new branches below)
    """
    try:
        if msg.type == "text":
            await _handle_text(msg)
        elif msg.type == "audio":
            await _handle_audio(msg)
        elif msg.type == "image":
            await _handle_image(msg)
        else:
            await send_text(msg.wa_id, "Sorry, I can't read that yet.")
    except Exception:
        log.exception("Failed to handle message %s from %s", msg.message_id, msg.wa_id)
        try:
            await send_text(msg.wa_id, FALLBACK_REPLY)
        except Exception:
            log.exception("Failed to send fallback reply to %s", msg.wa_id)


async def _handle_text(msg: IncomingMessage) -> None:
    await _handle_founder_words(msg, msg.text or "")
    text = msg.text or ""

    # Role 4: Multi-turn Scheme Navigator
    scheme_reply = handle_scheme_flow(
        founder_id=msg.wa_id,
        text=text,
    )

    if scheme_reply is not None:
        await send_text(msg.wa_id, scheme_reply)
        return

    # TODO (role 2): extract transactions from text
    await send_text(msg.wa_id, f"Echo: {msg.text}")


async def _handle_audio(msg: IncomingMessage) -> None:
    audio_bytes, mime = await download_media(msg.media_id)
    try:
        text = await ai.transcribe(audio_bytes, mime)
    except ai.NoSpeech:
        await _reply(msg, ai.UNCLEAR_REPLY)
        return
    await _handle_founder_words(msg, text)


async def _handle_founder_words(msg: IncomingMessage, text: str) -> None:
    """Shared path for typed and spoken messages."""
    # TODO: pass the last read-back sent to this founder (needs per-founder state, Role 3)
    # so "haan" / "nahi, 14" can be resolved against it.
    u = await ai.understand(text, founder_id=msg.wa_id)

    if u.intent in ("transaction", "confirm_no") and u.transactions:
        # TODO (role 3): flow 03 says save only after she confirms. Until there is a
        # pending-entry store, complete entries are saved straight away.
        if u.complete:
            for tx in u.transactions:
                await ai.add_transaction(tx)
        await _reply(msg, u.reply)
    elif u.intent == "confirm_yes":
        await _reply(msg, "लिख लिया। कल की बिक्री भी बताना।")
    else:
        # TODO (role 4): route "question" to scheme flow 04, "handoff" to mentor flow 05.
        await _reply(msg, u.reply or "ठीक है। आज की बिक्री या खर्च बताइए।")


async def _reply(msg: IncomingMessage, text: str) -> None:
    await send_text(msg.wa_id, text)
    if settings.voice_replies:
        try:
            audio, mime = await ai.synthesize(text)
            await send_audio(msg.wa_id, audio, mime)
        except Exception:
            # The text already went out; a failed voice copy shouldn't trigger the fallback.
            log.exception("Voice reply failed for %s", msg.wa_id)


async def _handle_image(msg: IncomingMessage) -> None:
    # TODO (role 2): read bill/receipt image and extract transactions
    await send_text(msg.wa_id, "Image received")