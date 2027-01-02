import logging
from collections import deque
from functools import partial
from typing import Optional

from app.schemas.messages import IncomingMessage
from app.config import settings

from app.services import interfaces as ai
from app.services import demo_ledger
from app.services import mentor_requests

from app.services.chat_pdf import (
    handle_pdf,
    send_business_plan_pdf,
)
from app.services.scheme_flow import handle_scheme_flow

from app.services.mentor_flow import (
    is_mentor_intent,
    handle_mentor_flow,
    start_mentor_flow,
)

from app.services.mentor_demo import (
    get_demo_founder,
    create_demo_handoff,
)

from app.services.business_flow import (
    handle_business_flow,
    money_in,
    start_business_flow,
)

from app.services.confirmation import parse_confirmation

from app.services.conversation_state import (
    get_state,
    clear_state,
)

from app.whatsapp.client import (
    is_capturing,
    send_audio,
    send_buttons,
    send_text,
)

from app.whatsapp.media import download_media


log = logging.getLogger("saathi.router")

FALLBACK_REPLY = (
    "Kuch gadbad ho gayi, kripya dobara try karein."
)

_context: dict[str, str] = {}

_waiting: dict[str, dict[str, ai.Transaction]] = {}

_asked: dict[str, set[str]] = {}

_history: dict[str, deque[str]] = {}


def _remember(wa_id: str, who: str, text: str) -> None:
    """Store recent conversation history."""

    _history.setdefault(
        wa_id,
        deque(maxlen=12),
    ).append(f"{who}: {text[:1500]}")


async def handle_message(
    msg: IncomingMessage,
    *,
    raise_errors: bool = False,
) -> None:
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

        if raise_errors:
            raise
           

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

    # ----------------------------------------
    # Public demo session isolation
    # ----------------------------------------

    web = msg.wa_id.startswith(ai.DEMO_PREFIX)

    if web:
        for key in demo_ledger.touch(msg.wa_id):

            clear_state(key)

            for store in (
                _history,
                _context,
                _waiting,
                _asked,
            ):
                store.pop(key, None)

    # ----------------------------------------
    # PDF document requests
    # ----------------------------------------

    if await handle_pdf(msg.wa_id, text):
        return

    history = "\n".join(
        _history.get(msg.wa_id, ())
    )

    _remember(
        msg.wa_id,
        "Founder",
        text,
    )

    # ----------------------------------------
    # Transaction confirmations
    # ----------------------------------------

    state = get_state(msg.wa_id)

    if state.flow == "idle":

        answer = parse_confirmation(text)

        if answer in ("yes", "no"):

            await _resolve_pending(
                msg,
                answer,
            )

            return

    # ----------------------------------------
    # Role 2: Business-in-a-Box
    # ----------------------------------------

    business = await handle_business_flow(
        msg.wa_id,
        text,
        history,
    )

    if business is not None:

        if business.plan:

            _remember(
                msg.wa_id,
                "Saathi",
                business.plan,
            )

            await send_text(
                msg.wa_id,
                business.plan,
            )

            await send_business_plan_pdf(
                msg.wa_id,
                business.plan,
            )

        await _reply(
            msg,
            business.say,
        )

        return

    # ----------------------------------------
    # Role 4: Mentor Handoff
    # ----------------------------------------

    demo_enabled = (
        not web
        and settings.dry_run
        and settings.mentor_demo_mode
    )

    if web and (
        is_mentor_intent(text)
        or state.flow == "mentor"
    ):
        await send_text(
            msg.wa_id,
            "Mentor referrals are available through "
            "registered WhatsApp accounts.",
        )

        return

    # Real mentor requests are available only
    # outside the public web demo.

    mentor_saved = (
        not web
        and not demo_enabled
        and mentor_requests.is_enabled()
    )

    if mentor_saved and get_state(msg.wa_id).flow == "idle":

        command_reply = mentor_requests.handle_request_command(
            msg.wa_id,
            text,
        )

        if command_reply is not None:

            await _reply(
                msg,
                command_reply,
            )

            return

    # Public demo sessions must not invoke the
    # real mentor handoff workflow.

    mentor_result = None

    if not web:

        mentor_result = handle_mentor_flow(
            founder_id=msg.wa_id,
            text=text,
            profile_provider=(
                get_demo_founder
                if demo_enabled
                else mentor_requests.find_founder
                if mentor_saved
                else None
            ),
            submit_provider=(
                create_demo_handoff
                if demo_enabled
                else partial(
                    mentor_requests.submit,
                    msg.wa_id,
                )
                if mentor_saved
                else None
            ),
        )

    if mentor_result is not None:

        reply = mentor_result.reply

        if demo_enabled:

            reply = "[DEMO MODE]\n\n" + reply

        elif mentor_result.submitted:

            reply += (
                "\n\n"
                + mentor_requests.HOW_TO_FOLLOW_UP
            )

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

        if web:

            await send_text(
                msg.wa_id,
                "Mentor referrals are available through "
                "registered WhatsApp accounts.",
            )

            return

        state = get_state(msg.wa_id)

        if state.flow != "idle":

            await send_text(
                msg.wa_id,
                "Pehle current conversation complete "
                "karein ya cancel likhein.",
            )

            return

        if mentor_saved:

            open_reply = mentor_requests.open_request_reply(
                msg.wa_id
            )

            if open_reply is not None:

                await _reply(
                    msg,
                    open_reply,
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

    # AI-detected business request.

    if (
        u.intent == "start_business"
        and get_state(msg.wa_id).flow == "idle"
    ):

        result = start_business_flow(
            msg.wa_id,
            u.business_idea,
            money_in(text),
        )

        await _reply(
            msg,
            result.say,
        )

        return

    # Weekly financial report.

    if u.intent == "weekly_report":

        await _reply(
            msg,
            await ai.weekly_report(msg.wa_id),
        )

        return

    # ----------------------------------------
    # Role 3: Transaction handling
    # ----------------------------------------

    if u.transactions and u.intent in (
        "transaction",
        "confirm_no",
    ):

        await _record_entries(
            msg,
            u,
            replace=u.intent == "confirm_no",
        )

    elif u.intent in (
        "confirm_yes",
        "confirm_no",
    ):

        answer = (
            "yes"
            if u.intent == "confirm_yes"
            else "no"
        )

        await _resolve_pending(
            msg,
            answer,
        )

    else:

        await _reply(
            msg,
            u.reply
            or await ai.answer_question(
                text,
                history,
            ),
        )


async def _record_entries(
    msg: IncomingMessage,
    u: ai.Understanding,
    replace: bool,
) -> None:
    """Save pending entries and request confirmation."""

    old = (
        _asked.get(msg.wa_id, set())
        if replace
        else set()
    )

    saved = {}

    if u.complete:

        try:

            for tx in u.transactions:

                if tx.founder_id != msg.wa_id:
                    raise ValueError(
                        "Transaction sender mismatch"
                    )

                row = await ai.add_transaction(tx)

                saved[str(row[0])] = tx

        except Exception:

            # Reject partial entries when saving fails.

            await _reject(msg, set(saved))

            raise

    if old:

        await _reject(
            msg,
            old,
        )

    waiting = _waiting.setdefault(
        msg.wa_id,
        {},
    )

    if not u.complete:

        _asked.pop(msg.wa_id, None)

        _context[msg.wa_id] = u.context

        await _reply(
            msg,
            u.reply,
        )

        return

    if waiting:

        waiting.update(saved)

        await _ask(msg)

        return

    waiting.update(saved)

    _asked[msg.wa_id] = set(waiting)

    _context[msg.wa_id] = u.context

    await _reply(
        msg,
        u.reply,
        buttons=["Haan", "Nahi"],
    )


async def _ask(msg: IncomingMessage) -> None:
    """Read back waiting entries and ask for confirmation."""

    waiting = _waiting[msg.wa_id]

    reply, context = ai.read_back(
        list(waiting.values())
    )

    _asked[msg.wa_id] = set(waiting)

    _context[msg.wa_id] = context

    await _reply(
        msg,
        reply,
        buttons=["Haan", "Nahi"],
    )


async def _reject(
    msg: IncomingMessage,
    ids: set[str],
) -> None:
    """Reject entries that are still pending."""

    if not ids:
        return

    for row in await ai.get_pending_transactions(
        msg.wa_id
    ):

        if str(row[0]) in ids:

            await ai.reject_transaction(
                transaction_id=row[0],
                business_id=row[1],
                founder_id=msg.wa_id,
            )

    for transaction_id in ids:

        _waiting.get(
            msg.wa_id,
            {},
        ).pop(transaction_id, None)


async def _resolve_pending(
    msg: IncomingMessage,
    answer: str,
) -> None:
    """Confirm or reject pending transactions."""

    pending = await ai.get_pending_transactions(
        msg.wa_id
    )

    if not pending:

        _waiting.pop(msg.wa_id, None)

        _asked.pop(msg.wa_id, None)

        await _reply(
            msg,
            "Koi pending transaction nahi mila. "
            "Pehle apni sale ya expense batayein.",
        )

        return

    asked = _asked.get(
        msg.wa_id,
        set(),
    )

    entries = [
        row
        for row in pending
        if str(row[0]) in asked
    ]

    if not entries and len(pending) == 1:

        entries = pending

    if entries:

        act = (
            ai.confirm_transaction
            if answer == "yes"
            else ai.reject_transaction
        )

        for row in entries:

            await act(
                transaction_id=row[0],
                business_id=row[1],
                founder_id=msg.wa_id,
            )

        _asked.pop(msg.wa_id, None)

        _context.pop(msg.wa_id, None)

        await _reply(
            msg,
            "लिख लिया।"
            if answer == "yes"
            else "ठीक है, save नहीं किया। दोबारा बताइए।",
        )

    # Read back anything that still needs confirmation.

    done = {
        str(row[0])
        for row in entries
    }

    known = _waiting.get(
        msg.wa_id,
        {},
    )

    _waiting[msg.wa_id] = {
        str(row[0]): known.get(str(row[0]))
        or ai.transaction_from_row(
            row,
            msg.wa_id,
        )
        for row in pending
        if str(row[0]) not in done
    }

    if _waiting[msg.wa_id]:

        await _ask(msg)


async def _reply(
    msg: IncomingMessage,
    text: str,
    buttons: Optional[list[str]] = None,
) -> None:
    """Send text, buttons and optional voice replies."""

    _remember(
        msg.wa_id,
        "Saathi",
        text,
    )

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

    if settings.voice_replies and not is_capturing():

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
    """Read a bill photo and request confirmation."""

    image, mime = await download_media(
        msg.media_id
    )

    u = await ai.read_bill(
        image,
        mime,
        msg.wa_id,
    )

    if u.transactions:

        await _record_entries(
            msg,
            u,
            replace=False,
        )

    else:

        await _reply(
            msg,
            u.reply,
        )