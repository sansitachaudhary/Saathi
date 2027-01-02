"""Seams between the bot and the other roles.

Role 2 functions call packages/ai (Gemini) and packages/speech (Sarvam) when
USE_REAL_AI=true; otherwise they return fixed stub values so the bot runs and
tests pass with no keys. The packages are imported lazily so bot-api does not
depend on them in stub mode.
"""
import logging
from typing import Literal, Optional
from decimal import Decimal

from pydantic import BaseModel

from app.config import settings

log = logging.getLogger("saathi.interfaces")

from packages.db.ledger.businesses import get_default_business
from packages.db.ledger.summaries import generate_weekly_report

from packages.db.ledger.transactions import (
    add_transaction as save_transaction,
    confirm_transaction as confirm_saved_transaction,
    reject_transaction as reject_saved_transaction,
)
from packages.db.ledger.transactions import (
    get_pending_transactions as fetch_pending_transactions,
    get_transactions as fetch_transactions,
)

class Transaction(BaseModel):
    founder_id: str
    type: str                 # "sale" or "expense"
    item: Optional[str] = None
    item_hi: Optional[str] = None   # Hindi name, for reading back
    quantity: Optional[float] = None
    unit: Optional[str] = None
    unit_price: Optional[float] = None
    amount: Optional[float] = None
    date: Optional[str] = None
    confidence: float = 0.0


class Understanding(BaseModel):
    """What the founder's message means, plus the reply Saathi should send."""
    intent: Literal["transaction", "confirm_yes", "confirm_no", "question", "handoff",
                    "weekly_report", "start_business", "other"]
    transactions: list[Transaction] = []
    reply: str
    complete: bool = True     # False while a price/amount is still missing
    business_idea: str = ""   # for start_business, if she already said what
    context: str = ""         # pass back as last_readback with her next message


class NoSpeech(Exception):
    """The voice note had no recognisable speech."""


UNCLEAR_REPLY = "आवाज़ साफ़ नहीं आई। एक बार फिर बोलिए?"
BUSY_REPLY = "अभी जवाब देने में दिक्कत हो रही है। थोड़ी देर बाद फिर भेजिए।"
TELL_ME_REPLY = "ठीक है। आज की बिक्री या खर्च बताइए।"

# Web chat visitors are "demo:<session>". They share one demo founder in the database, so
# the entries each visitor made are remembered here to keep their confirmations apart.
DEMO_PREFIX = "demo:"
_demo_entries: dict[str, set[str]] = {}


def _ledger_phone(founder_id: str) -> str:
    return settings.demo_founder_phone if founder_id.startswith(DEMO_PREFIX) else founder_id


# ---------- Role 2 ----------

async def transcribe(audio: bytes, mime_type: str) -> str:
    if not settings.use_real_ai:
        return "aaj 40 packet bike"  # stub
    from saathi_speech import EmptyTranscript, transcribe as sarvam_stt
    try:
        t = await sarvam_stt(audio, mime_type, api_key=settings.sarvam_api_key or None)
    except EmptyTranscript as e:
        raise NoSpeech() from e
    return t.text


async def understand(text: str, founder_id: str, last_readback: Optional[str] = None) -> Understanding:
    """Intent + transactions + the Hindi read-back for one message."""
    if not settings.use_real_ai:
        tx = Transaction(founder_id=founder_id, type="sale", item="packet", quantity=40, confidence=0.5)
        return Understanding(intent="transaction", transactions=[tx],
                             reply="Maine likha: sale 40 packet. Sahi hai?")  # stub

    from saathi_ai import ExtractionError, extract
    try:
        ex = await extract(text, last_readback=last_readback,
                           api_key=settings.gemini_api_key or None,
                           model=settings.gemini_model or None)
    except ExtractionError:
        log.exception("Could not understand a message")
        return Understanding(intent="other", reply=BUSY_REPLY, complete=False)

    return _understanding(ex, founder_id)


def _understanding(ex, founder_id: str) -> Understanding:
    from saathi_ai import conversation_context, missing_question, readback
    txs = [
        Transaction(founder_id=founder_id, **t.model_dump())
        for t in ex.transactions
    ]
    # Must match readback(): it asks for a missing price, or else asks "is this right?".
    complete = all(missing_question(t) is None for t in ex.transactions)
    reply = readback(ex) if ex.transactions else ""
    context = conversation_context(ex, reply) if ex.transactions else ""
    return Understanding(intent=ex.intent, transactions=txs, reply=reply,
                         complete=complete, context=context,
                         business_idea=ex.business_idea or "")


async def read_bill(image: bytes, mime_type: str, founder_id: str) -> Understanding:
    """One entry for the bill's total, or intent "other" with a reply if it can't be read."""
    if not settings.use_real_ai:
        return Understanding(intent="other", reply="Image received", complete=False)  # stub
    from saathi_ai import UNREADABLE_BILL, ExtractionError, read_bill as gemini_read_bill
    try:
        ex = await gemini_read_bill(image, mime_type, api_key=settings.gemini_api_key or None,
                                    model=settings.gemini_model or None)
    except ExtractionError:
        log.exception("Could not read a bill photo")
        return Understanding(intent="other", reply=BUSY_REPLY, complete=False)
    if ex is None:
        return Understanding(intent="other", reply=UNREADABLE_BILL, complete=False)
    return _understanding(ex, founder_id)


async def answer_question(text: str, history: str) -> str:
    """Saathi's answer to an open business question."""
    if not settings.use_real_ai:
        return TELL_ME_REPLY  # stub
    from saathi_ai import ExtractionError, answer_question as gemini_answer
    try:
        return await gemini_answer(text, history, api_key=settings.gemini_api_key or None,
                                   model=settings.gemini_model or None)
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
        return f"Plan: {idea}", "kal ka kaam"  # stub
    from saathi_ai import ExtractionError, make_plan, plan_text
    try:
        plan = await make_plan(idea, place, money, skills, api_key=settings.gemini_api_key or None,
                               model=settings.gemini_model or None)
    except ExtractionError:
        log.exception("Could not make a business plan")
        return None
    return plan_text(plan), plan.weeks[0][0]


def transaction_from_row(row, founder_id: str) -> Transaction:
    """A pending database row (see get_pending_transactions) as a Transaction."""
    _, _, kind, amount, quantity, description, day, *_ = row
    return Transaction(
        founder_id=founder_id,
        type="sale" if kind == "income" else "expense",
        item=description,
        quantity=None if quantity is None else float(quantity),
        amount=float(amount),
        date=str(day) if day else None,
    )


def read_back(transactions: list[Transaction]) -> tuple[str, str]:
    """Ask her to confirm these entries together. Returns (reply, context), where
    context is the last_readback for her next message."""
    if not settings.use_real_ai:
        body = " aur ".join(
            " ".join(str(x) for x in (t.type, t.quantity, t.item, t.amount) if x is not None)
            for t in transactions)
        return f"Maine likha: {body}. Sahi hai?", ""  # stub

    from datetime import date
    from saathi_ai import Extraction, conversation_context, hindi_name, readback
    ex = Extraction.model_validate({
        "intent": "transaction",
        "needs_clarification": False,
        "transactions": [
            {**t.model_dump(exclude={"founder_id"}),
             "item": t.item or "saamaan",
             "item_hi": t.item_hi or hindi_name(t.item or "saamaan"),
             "date": t.date or date.today().isoformat()}
            for t in transactions
        ],
    })
    reply = readback(ex)
    return reply, conversation_context(ex, reply)


async def extract_transaction(text: str, founder_id: str) -> Transaction:
    """Kept for callers that want one transaction. Prefer understand()."""
    u = await understand(text, founder_id)
    if not u.transactions:
        return Transaction(founder_id=founder_id, type="unknown", confidence=0.0)
    return u.transactions[0]


async def synthesize(text: str, language: str = "hi-IN") -> tuple[bytes, str]:
    """Reply text -> (audio bytes, mime type)."""
    if not settings.use_real_ai:
        return b"fake-ogg", "audio/ogg"  # stub
    from saathi_speech import synthesize as sarvam_tts
    return await sarvam_tts(text, language_code=language, api_key=settings.sarvam_api_key or None)


# ---------- Role 3 implements this ----------


async def add_transaction(tx: Transaction) -> tuple:
    """
    Save an AI-extracted transaction as pending. Returns the saved row (id first).

    The founder's WhatsApp number is resolved to their
    database UUID, and their business is selected.
    """

    # 1. Resolve founder and business
    result = get_default_business(_ledger_phone(tx.founder_id))

    if result["status"] == "not_found":
        raise ValueError("Founder not registered.")

    if result["status"] == "no_business":
        raise ValueError("Founder has no registered business.")

    if result["status"] == "selection_required":
        raise ValueError("Founder must select a business.")

    founder = result["founder"]
    business = result["business"]

    founder_id = founder[0]
    business_id = business[0]

    # 2. Map AI transaction type to database type
    if tx.type == "sale":
        transaction_type = "income"
    elif tx.type == "expense":
        transaction_type = "expense"
    else:
        raise ValueError(f"Unsupported transaction type: {tx.type}")

    # 3. Determine amount
    amount = tx.amount

    if amount is None and tx.quantity is not None and tx.unit_price is not None:
        amount = Decimal(str(tx.quantity)) * Decimal(str(tx.unit_price))

    if amount is None:
        raise ValueError("Transaction amount is missing.")

    # 4. Prepare database data
    data = {
        "transaction_type": transaction_type,
        "amount": amount,
        "quantity": tx.quantity,
        "description": tx.item,
        "transaction_date": tx.date,
    }

    # 5. Save using existing ledger function.
    # Database default sets confirmation_status to pending.
    row = save_transaction(
        business_id=business_id,
        founder_id=founder_id,
        data=data,
    )
    if tx.founder_id.startswith(DEMO_PREFIX):
        _demo_entries.setdefault(tx.founder_id, set()).add(str(row[0]))
    return row


async def confirm_transaction(transaction_id, business_id, founder_id):
    """Confirm a pending transaction using the founder's WhatsApp number."""

    result = get_default_business(_ledger_phone(founder_id))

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


async def reject_transaction(transaction_id, business_id, founder_id):
    """Reject a pending transaction using the founder's WhatsApp number."""

    result = get_default_business(_ledger_phone(founder_id))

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

async def get_pending_transactions(founder_phone: str):
    """Retrieve pending transactions for a founder."""

    result = get_default_business(_ledger_phone(founder_phone))

    if result["status"] != "selected":
        raise ValueError("Could not resolve founder's business.")

    founder_id = result["founder"][0]
    business_id = result["business"][0]

    transactions = fetch_pending_transactions(
        business_id=business_id,
        founder_id=founder_id,
    )

    if founder_phone.startswith(DEMO_PREFIX):
        mine = _demo_entries.get(founder_phone, set())
        return [row for row in transactions if str(row[0]) in mine]

    return transactions


async def weekly_report(founder_phone: str) -> str:
    """This week's sales, expenses and one tip, from confirmed entries only.
    Also saves the week's totals in weekly_reports."""
    if not settings.use_real_ai:
        return "Is hafte ka hisaab"  # stub

    from datetime import date
    from saathi_ai import weekly_message

    result = get_default_business(_ledger_phone(founder_phone))
    if result["status"] != "selected":
        raise ValueError("Could not resolve founder's business.")
    founder_id, business_id = result["founder"][0], result["business"][0]

    generate_weekly_report(business_id=business_id, founder_id=founder_id)

    # Columns in table order; see packages/db/migrations/001_initial_schema.sql.
    entries = [
        {"type": "sale" if kind == "income" else "expense", "item": item, "amount": amount, "date": day}
        for _, _, kind, amount, _, item, day, status, *_ in fetch_transactions(business_id, founder_id)
        if status == "confirmed"
    ]
    return weekly_message(entries, date.today())
