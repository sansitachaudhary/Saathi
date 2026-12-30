
import logging
from typing import Optional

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

from app.services.confirmation import parse_confirmation
from app.services.conversation_state import get_state

from app.whatsapp.client import (
    send_audio,
    send_buttons,
    send_text,
)

from app.whatsapp.media import download_media


log = logging.getLogger("saathi.router")


FALLBACK_REPLY = (
    "Kuch gadbad ho gayi, kripya dobara try karein."
)

# Stores the latest read-back context for each founder.
_context: dict[str, str] = {}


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

    # A yes/no belongs to the ledger only when no other
    # conversation is active.
    state = get_state(msg.wa_id)

    if state.flow == "idle":
        answer = parse_confirmation(text)

        if answer in ("yes", "no"):
            await _resolve_pending(msg, answer)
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
        last_readback=_context.get(msg.wa_id),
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

    if u.intent == "transaction" and u.transactions:

        _context[msg.wa_id] = u.context

        if u.complete:

            # Save transactions as pending in the database.
            for tx in u.transactions:
                await ai.add_transaction(tx)

            # Ask founder to confirm or reject.
            await _reply(
                msg,
                u.reply,
                buttons=["Haan", "Nahi"],
            )

        else:
            await _reply(msg, u.reply)

    elif u.intent in ("confirm_yes", "confirm_no"):

        answer = (
            "yes"
            if u.intent == "confirm_yes"
            else "no"
        )

        await _resolve_pending(msg, answer)

    else:

        await _reply(
            msg,
            u.reply or
            "ठीक है। आज की बिक्री या खर्च बताइए।",
        )


async def _resolve_pending(
    msg: IncomingMessage,
    answer: str,
) -> None:
    """Confirm or reject a pending database transaction."""

    pending = await ai.get_pending_transactions(
        msg.wa_id
    )

    if not pending:
        await _reply(
            msg,
            "Koi pending transaction nahi mila. "
            "Pehle apni sale ya expense batayein.",
        )
        return

    if len(pending) > 1:
        await _reply(
            msg,
            "Aapke paas multiple pending transactions hain. "
            "Please resolve them one at a time.",
        )
        return

    entry = pending[0]

    if answer == "yes":

        await ai.confirm_transaction(
            transaction_id=entry[0],
            business_id=entry[1],
            founder_id=msg.wa_id,
        )

        await _reply(msg, "लिख लिया।")

    else:

        await ai.reject_transaction(
            transaction_id=entry[0],
            business_id=entry[1],
            founder_id=msg.wa_id,
        )

        await _reply(
            msg,
            "ठीक है, save नहीं किया। दोबारा बताइए।",
        )


async def _reply(
    msg: IncomingMessage,
    text: str,
    buttons: Optional[list[str]] = None,
) -> None:
    """Send text (or buttons) and optionally a voice response."""

    if buttons:
        await send_buttons(
            msg.wa_id,
            text,
            buttons,
        )
    else:
        await send_text(
            msg.wa_id,
            text,
        )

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
