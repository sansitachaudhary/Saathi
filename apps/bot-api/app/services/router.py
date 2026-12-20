import logging

from app.schemas.messages import IncomingMessage
from app.services import interfaces as ai
from app.whatsapp.client import send_text
from app.whatsapp.media import download_media

log = logging.getLogger("saathi.router")

FALLBACK_REPLY = "Kuch gadbad ho gayi, kripya dobara try karein."


async def handle_message(msg: IncomingMessage) -> None:
    """Entry point for every incoming WhatsApp message.

    Other roles plug in here:
      - Role 2: ai.transcribe, ai.extract_transaction, ai.synthesize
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
    # TODO (role 2): run extract_transaction on text too, not only voice notes
    await send_text(msg.wa_id, f"Echo: {msg.text}")


async def _handle_audio(msg: IncomingMessage) -> None:
    audio_bytes, mime = await download_media(msg.media_id)
    text = await ai.transcribe(audio_bytes, mime)
    tx = await ai.extract_transaction(text, founder_id=msg.wa_id)
    await ai.add_transaction(tx)

    reply = f"Maine likha: {tx.type} {tx.quantity} {tx.item}. Sahi hai?"
    await send_text(msg.wa_id, reply)
    # TODO (role 2): reply as a voice note
    #   audio_reply = await ai.synthesize(reply)
    #   await send_audio(msg.wa_id, audio_reply)


async def _handle_image(msg: IncomingMessage) -> None:
    # TODO (role 2): read bill/receipt image and extract transactions
    await send_text(msg.wa_id, "Image received")