"""Interfaces connecting AI, voice, and the ledger."""

import logging
from typing import Literal, Optional
from decimal import Decimal

from pydantic import BaseModel

from app.config import settings
from app.services import demo_ledger

from packages.db.ledger.businesses import get_default_business
from packages.db.ledger.summaries import generate_weekly_report

from packages.db.ledger.transactions import (
    add_transaction as save_transaction,
    confirm_transaction as confirm_saved_transaction,
    reject_transaction as reject_saved_transaction,
    get_pending_transactions as fetch_pending_transactions,
    get_transactions as fetch_transactions,
)


log = logging.getLogger("saathi.interfaces")


class Transaction(BaseModel):

    founder_id: str
    type: str
    item: Optional[str] = None
    item_hi: Optional[str] = None
    quantity: Optional[float] = None
    unit: Optional[str] = None
    unit_price: Optional[float] = None
    amount: Optional[float] = None
    date: Optional[str] = None
    confidence: float = 0.0


class Understanding(BaseModel):

    intent: Literal[
        "transaction",
        "confirm_yes",
        "confirm_no",
        "question",
        "handoff",
        "weekly_report",
        "start_business",
        "other",
    ]

    transactions: list[Transaction] = []
    reply: str
    complete: bool = True
    business_idea: str = ""
    context: str = ""


class NoSpeech(Exception):
    """The voice note had no recognisable speech."""


UNCLEAR_REPLY = "à¤†à¤µà¤¾à¤œà¤¼ à¤¸à¤¾à¤«à¤¼ à¤¨à¤¹à¥€à¤‚ à¤†à¤ˆà¥¤ à¤à¤• à¤¬à¤¾à¤° à¤«à¤¿à¤° à¤¬à¥‹à¤²à¤¿à¤?"
BUSY_REPLY = "à¤…à¤­à¥€ à¤œà¤µà¤¾à¤¬ à¤¦à¥‡à¤¨à¥‡ à¤®à¥‡à¤‚ à¤¦à¤¿à¤•à¥à¤•à¤¤ à¤¹à¥‹ à¤°à¤¹à¥€ à¤¹à¥ˆà¥¤ à¤¥à¥‹à¤¡à¤¼à¥€ à¤¦à¥‡à¤° à¤¬à¤¾à¤¦ à¤«à¤¿à¤° à¤­à¥‡à¤œà¤¿à¤à¥¤"
TELL_ME_REPLY = "à¤ à¥€à¤• à¤¹à¥ˆà¥¤ à¤†à¤œ à¤•à¥€ à¤¬à¤¿à¤•à¥à¤°à¥€ à¤¯à¤¾ à¤–à¤°à¥à¤š à¤¬à¤¤à¤¾à¤‡à¤à¥¤"

DEMO_PREFIX = demo_ledger.PREFIX


# ---------- Role 2 ----------

async def transcribe(
    audio: bytes,
    mime_type: str,
) -> str:

    if not settings.use_real_ai:
        return "aaj 40 packet bike"

    from saathi_speech import (
        EmptyTranscript,
        transcribe as sarvam_stt,
    )

    try:

        result = await sarvam_stt(
            audio,
            mime_type,
            api_key=settings.sarvam_api_key or None,
        )

    except EmptyTranscript as exc:
        raise NoSpeech() from exc

    return result.text


async def understand(
    text: str,
    founder_id: str,
    last_readback: Optional[str] = None,
) -> Understanding:

    if not settings.use_real_ai:

        tx = Transaction(
            founder_id=founder_id,
            type="sale",
            item="packet",
            quantity=40,
            confidence=0.5,
        )

        return Understanding(
            intent="transaction",
            transactions=[tx],
            reply="Maine likha: sale 40 packet. Sahi hai?",
        )

    from saathi_ai import ExtractionError, extract

    try:

        ex = await extract(
            text,
            last_readback=last_readback,
            api_key=settings.gemini_api_key or None,
            model=settings.gemini_model or None,
        )

    except ExtractionError:

        log.exception("Could not understand a message")

        return Understanding(
            intent="other",
            reply=BUSY_REPLY,
            complete=False,
        )

    return _understanding(ex, founder_id)


def _understanding(ex, founder_id: str) -> Understanding:

    from saathi_ai import (
        conversation_context,
        missing_question,
        readback,
    )

    txs = [
        Transaction(
            founder_id=founder_id,
            **t.model_dump(),
        )
        for t in ex.transactions
    ]

    complete = all(
        missing_question(t) is None
        for t in ex.transactions
    )

    reply = readback(ex) if ex.transactions else ""

    context = (
        conversation_context(ex, reply)
        if ex.transactions
        else ""
    )

    return Understanding(
        intent=ex.intent,
        transactions=txs,
        reply=reply,
        complete=complete,
        context=context,
        business_idea=ex.business_idea or "",
    )


async def read_bill(
    image: bytes,
    mime_type: str,
    founder_id: str,
) -> Understanding:

    if not settings.use_real_ai:

        return Understanding(
            intent="other",
            reply="Image received",
            complete=False,
        )

    from saathi_ai import (
        UNREADABLE_BILL,
        ExtractionError,
        read_bill as gemini_read_bill,
    )

    try:

        ex = await gemini_read_bill(
            image,
            mime_type,
            api_key=settings.gemini_api_key or None,
            model=settings.gemini_model or None,
        )

    except ExtractionError:

        log.exception("Could not read a bill photo")

        return Understanding(
            intent="other",
            reply=BUSY_REPLY,
            complete=False,
        )

    if ex is None:

        return Understanding(
            intent="other",
            reply=UNREADABLE_BILL,
            complete=False,
        )

    return _understanding(ex, founder_id)


async def answer_question(
    text: str,
    history: str,
) -> str:

    if not settings.use_real_ai:
        return TELL_ME_REPLY

    from saathi_ai import (
        ExtractionError,
        answer_question as gemini_answer,
    )

    try:

        return await gemini_answer(
            text,
            history,
            api_key=settings.gemini_api_key or None,
            model=settings.gemini_model or None,
        )

    except ExtractionError:

        log.exception("Could not answer a question")

        return BUSY_REPLY


async def in_language(texts: list[str], language: str) -> list[str]:
    """Saathi's finished replies in the language she chose: "hi", "en" or "hinglish"."""
    if not settings.use_real_ai:
        return texts  # stub
    from saathi_ai import in_language as gemini_in_language
    return await gemini_in_language(texts, language, api_key=settings.gemini_api_key or None,
                                    model=settings.gemini_model or None)


async def make_business_plan(idea: str, place: str, money: str, skills: str) -> Optional[tuple[str, str]]:
    """The written start plan and tomorrow's task, or None if the AI is unavailable."""
    if not settings.use_real_ai:
        return f"Plan: {idea}", "kal ka kaam"

    from saathi_ai import (
        ExtractionError,
        make_plan,
        plan_text,
    )

    try:

        plan = await make_plan(
            idea,
            place,
            money,
            skills,
            api_key=settings.gemini_api_key or None,
            model=settings.gemini_model or None,
        )

    except ExtractionError:

        log.exception("Could not make a business plan")

        return None

    return plan_text(plan), plan.weeks[0][0]


def transaction_from_row(
    row,
    founder_id: str,
) -> Transaction:

    _, _, kind, amount, quantity, description, day, *_ = row

    return Transaction(
        founder_id=founder_id,
        type="sale" if kind == "income" else "expense",
        item=description,
        quantity=None if quantity is None else float(quantity),
        amount=float(amount),
        date=str(day) if day else None,
    )


def read_back(
    transactions: list[Transaction],
) -> tuple[str, str]:

    if not settings.use_real_ai:

        body = " aur ".join(
            " ".join(
                str(x)
                for x in (
                    t.type,
                    t.quantity,
                    t.item,
                    t.amount,
                )
                if x is not None
            )
            for t in transactions
        )

        return f"Maine likha: {body}. Sahi hai?", ""

    from datetime import date

    from saathi_ai import (
        Extraction,
        conversation_context,
        hindi_name,
        readback,
    )

    ex = Extraction.model_validate({
        "intent": "transaction",
        "needs_clarification": False,
        "transactions": [
            {
                **t.model_dump(exclude={"founder_id"}),
                "item": t.item or "saamaan",
                "item_hi": (
                    t.item_hi
                    or hindi_name(t.item or "saamaan")
                ),
                "date": t.date or date.today().isoformat(),
            }
            for t in transactions
        ],
    })

    reply = readback(ex)

    return reply, conversation_context(ex, reply)


async def extract_transaction(
    text: str,
    founder_id: str,
) -> Transaction:

    u = await understand(text, founder_id)

    if not u.transactions:

        return Transaction(
            founder_id=founder_id,
            type="unknown",
            confidence=0.0,
        )

    return u.transactions[0]


async def synthesize(
    text: str,
    language: str = "hi-IN",
) -> tuple[bytes, str]:

    if not settings.use_real_ai:
        return b"fake-ogg", "audio/ogg"

    from saathi_speech import synthesize as sarvam_tts

    return await sarvam_tts(
        text,
        language_code=language,
        api_key=settings.sarvam_api_key or None,
    )


# ---------- Role 3: Database and isolated demo ledger ----------

async def add_transaction(tx: Transaction) -> tuple:

    if tx.type == "sale":
        transaction_type = "income"

    elif tx.type == "expense":
        transaction_type = "expense"

    else:
        raise ValueError(
            f"Unsupported transaction type: {tx.type}"
        )

    amount = tx.amount

    if (
        amount is None
        and tx.quantity is not None
        and tx.unit_price is not None
    ):

        amount = (
            Decimal(str(tx.quantity))
            * Decimal(str(tx.unit_price))
        )

    if amount is None:
        raise ValueError("Transaction amount is missing.")

    data = {
        "transaction_type": transaction_type,
        "amount": amount,
        "quantity": tx.quantity,
        "description": tx.item,
        "transaction_date": tx.date,
    }

    # Web demo entries stay in temporary session storage.
    if tx.founder_id.startswith(DEMO_PREFIX):
        return demo_ledger.add(tx.founder_id, data)

    # Registered WhatsApp founders use PostgreSQL.
    result = get_default_business(tx.founder_id)

    if result["status"] == "not_found":
        raise ValueError("Founder not registered.")

    if result["status"] == "no_business":
        raise ValueError("Founder has no registered business.")

    if result["status"] == "selection_required":
        raise ValueError("Founder must select a business.")

    founder_id = result["founder"][0]

    business_id = result["business"][0]

    return save_transaction(
        business_id=business_id,
        founder_id=founder_id,
        data=data,
    )


async def confirm_transaction(
    transaction_id,
    business_id,
    founder_id,
):

    if founder_id.startswith(DEMO_PREFIX):

        return demo_ledger.finish(
            founder_id,
            business_id,
            transaction_id,
            "confirmed",
        )

    result = get_default_business(founder_id)

    if result["status"] != "selected":
        raise ValueError("Could not resolve founder's business.")

    founder_uuid = result["founder"][0]

    selected_business_id = result["business"][0]

    if str(selected_business_id) != str(business_id):
        raise ValueError("Business mismatch.")

    return confirm_saved_transaction(
        transaction_id=transaction_id,
        business_id=business_id,
        founder_id=founder_uuid,
    )


async def reject_transaction(
    transaction_id,
    business_id,
    founder_id,
):

    if founder_id.startswith(DEMO_PREFIX):

        return demo_ledger.finish(
            founder_id,
            business_id,
            transaction_id,
            "rejected",
        )

    result = get_default_business(founder_id)

    if result["status"] != "selected":
        raise ValueError("Could not resolve founder's business.")

    founder_uuid = result["founder"][0]

    selected_business_id = result["business"][0]

    if str(selected_business_id) != str(business_id):
        raise ValueError("Business mismatch.")

    return reject_saved_transaction(
        transaction_id=transaction_id,
        business_id=business_id,
        founder_id=founder_uuid,
    )


async def get_pending_transactions(
    founder_phone: str,
):

    if founder_phone.startswith(DEMO_PREFIX):

        return demo_ledger.read(
            founder_phone,
            "pending",
        )

    result = get_default_business(founder_phone)

    if result["status"] != "selected":
        raise ValueError("Could not resolve founder's business.")

    return fetch_pending_transactions(
        business_id=result["business"][0],
        founder_id=result["founder"][0],
    )


async def weekly_report(
    founder_phone: str,
) -> str:

    if not settings.use_real_ai:
        return "Is hafte ka hisaab"

    from datetime import date
    from saathi_ai import weekly_message

    if founder_phone.startswith(DEMO_PREFIX):

        rows = demo_ledger.read(
            founder_phone,
            "confirmed",
        )

    else:

        result = get_default_business(founder_phone)

        if result["status"] != "selected":
            raise ValueError("Could not resolve founder's business.")

        founder_id = result["founder"][0]

        business_id = result["business"][0]

        generate_weekly_report(
            business_id=business_id,
            founder_id=founder_id,
        )

        rows = fetch_transactions(
            business_id,
            founder_id,
        )

    entries = [
        {
            "type": "sale" if kind == "income" else "expense",
            "item": item,
            "amount": amount,
            "date": day,
        }
        for _, _, kind, amount, _, item, day, status, *_ in rows
        if status == "confirmed"
    ]

    return weekly_message(
        entries,
        date.today(),
    )
