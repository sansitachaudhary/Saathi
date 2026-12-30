import logging

from app.schemas.messages import IncomingMessage
from app.services import interfaces as ai
from app.config import settings

from app.services.scheme_flow import handle_scheme_flow

from app.services.mentor_flow import (
    handle_mentor_flow,
    start_mentor_flow,
)

from app.services.mentor_demo import (
    get_demo_founder,
    create_demo_handoff,
)

from app.services.conversation_state import get_state

from app.whatsapp.client import send_audio, send_buttons, send_text
from app.whatsapp.media import download_media


log = logging.getLogger("saathi.router")

FALLBACK_REPLY = (
    "Kuch gadbad ho gayi, kripya dobara try karein."
)


# Entries waiting for Haan/Nahi. In memory until Role 3 stores them.
_pending: dict[str, list] = {}


async def handle_message(msg: IncomingMessage) -> None:
    """Entry point for incoming WhatsApp messages."""

    try:
        if msg.type == "text":
            await _handle_text(msg)

        elif msg.type == "audio":
            await _handle_audio(msg)

        elif msg.type == "image":
            await _handle_image(msg)

        else:
            await send_text(
                msg.wa_id,
                "Sorry, I can't read that yet.",
            )

    except Exception:
        log.exception("Failed to handle incoming message")

        try:
            await send_text(
                msg.wa_id,
                FALLBACK_REPLY,
            )

        except Exception:
            log.exception("Failed to send fallback reply")


async def _handle_text(msg: IncomingMessage) -> None:
    """Handle incoming text messages."""

    await _handle_founder_words(
        msg,
        msg.text or "",
    )


async def _handle_audio(msg: IncomingMessage) -> None:
    """Transcribe voice notes and process their content."""

    audio_bytes, mime = await download_media(
        msg.media_id
    )

    try:
        text = await ai.transcribe(
            audio_bytes,
            mime,
        )

    except ai.NoSpeech:
        await _reply(msg, ai.UNCLEAR_REPLY)
        return

    await _handle_founder_words(msg, text)


async def _handle_founder_words(
    msg: IncomingMessage,
    text: str,
) -> None:
    """Shared path for typed and spoken messages."""

    answer = text.strip().lower()

    if msg.wa_id in _pending and answer in ("haan", "nahi"):
        entries = _pending.pop(msg.wa_id)

        if answer == "haan":
            for tx in entries:
                await ai.add_transaction(tx)
            await _reply(msg, "लिख लिया।")
        else:
            await _reply(msg, "ठीक है, save नहीं किया। दोबारा बताइए।")

        return

    # ----------------------------------------
    # Role 4: Mentor Handoff
    # ----------------------------------------

    demo_enabled = (
        settings.dry_run
        and settings.mentor_demo_mode
    )

    mentor_result = handle_mentor_flow(
        founder_id=msg.wa_id,
        text=text,
        profile_provider=(
            get_demo_founder
            if demo_enabled
            else None
        ),
        submit_provider=(
            create_demo_handoff
            if demo_enabled
            else None
        ),
    )

    if mentor_result is not None:

        reply = mentor_result.reply

        if demo_enabled:
            reply = "[DEMO MODE]\n\n" + reply

        # Do not send mentor summaries to
        # external voice synthesis providers.
        await send_text(
            msg.wa_id,
            reply,
        )

        return

    # ----------------------------------------
    # Role 4: Scheme Navigator
    # ----------------------------------------

    scheme_reply = handle_scheme_flow(
        founder_id=msg.wa_id,
        text=text,
    )

    if scheme_reply is not None:

        await _reply(
            msg,
            scheme_reply,
        )

        return

    # ----------------------------------------
    # Role 2: AI understanding
    # ----------------------------------------

    u = await ai.understand(
        text,
        founder_id=msg.wa_id,
    )

    # AI-detected mentor request.

    if u.intent == "handoff":

        state = get_state(msg.wa_id)

        if state.flow != "idle":

            await send_text(
                msg.wa_id,
                "Pehle current conversation complete "
                "karein ya cancel likhein.",
            )

            return

        mentor_result = start_mentor_flow(
            msg.wa_id
        )

        reply = mentor_result.reply

        if demo_enabled:
            reply = "[DEMO MODE]\n\n" + reply

        await send_text(
            msg.wa_id,
            reply,
        )

        return

    # ----------------------------------------
    # Role 3: Transaction handling
    # ----------------------------------------

    if (
        u.intent in ("transaction", "confirm_no")
        and u.transactions
    ):

        if u.complete:
            _pending[msg.wa_id] = u.transactions
            await _reply(msg, u.reply, buttons=["Haan", "Nahi"])
        else:
            await _reply(msg, u.reply)

    elif u.intent == "confirm_yes":

        await _reply(
            msg,
            "लिख लिया। कल की बिक्री भी बताना।",
        )

    else:

        await _reply(
            msg,
            u.reply or
            "ठीक है। आज की बिक्री या खर्च बताइए।",
        )


async def _reply(
    msg: IncomingMessage,
    text: str,
    buttons: list[str] | None = None,
) -> None:
    """Send text (or buttons) and optionally a voice response."""

    if buttons:
        await send_buttons(msg.wa_id, text, buttons)
    else:
        await send_text(msg.wa_id, text)

    if settings.voice_replies:

        try:
            audio, mime = await ai.synthesize(text)

            await send_audio(
                msg.wa_id,
                audio,
                mime,
            )

        except Exception:
            log.exception("Voice reply failed")


async def _handle_image(msg: IncomingMessage) -> None:
    """Acknowledge incoming images."""

    # TODO: Extract transactions from receipts.

    await send_text(
        msg.wa_id,
        "Image received",
    )