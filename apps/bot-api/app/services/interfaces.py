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

from packages.db.ledger.transactions import (
    add_transaction as save_transaction,
    confirm_transaction as confirm_saved_transaction,
    reject_transaction as reject_saved_transaction,
)
from packages.db.ledger.transactions import (
    get_pending_transactions as fetch_pending_transactions,
)
class Transaction(BaseModel):
    founder_id: str
    type: str                 # "sale" or "expense"
    item: Optional[str] = None
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    amount: Optional[float] = None
    date: Optional[str] = None
    confidence: float = 0.0


class Understanding(BaseModel):
    """What the founder's message means, plus the reply Saathi should send."""
    intent: Literal["transaction", "confirm_yes", "confirm_no", "question", "handoff", "other"]
    transactions: list[Transaction] = []
    reply: str
    complete: bool = True     # False while a price/amount is still missing
    context: str = ""         # pass back as last_readback with her next message


class NoSpeech(Exception):
    """The voice note had no recognisable speech."""


UNCLEAR_REPLY = "आवाज़ साफ़ नहीं आई। एक बार फिर बोलिए?"
BUSY_REPLY = "अभी जवाब देने में दिक्कत हो रही है। थोड़ी देर बाद फिर भेजिए।"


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

    from saathi_ai import ExtractionError, conversation_context, extract, missing_question, readback
    try:
        ex = await extract(text, last_readback=last_readback,
                           api_key=settings.gemini_api_key or None,
                           model=settings.gemini_model or None)
    except ExtractionError:
        log.exception("Could not understand a message")
        return Understanding(intent="other", reply=BUSY_REPLY, complete=False)

    txs = [
        Transaction(founder_id=founder_id, type=t.type, item=t.item, quantity=t.quantity,
                    unit_price=t.unit_price, amount=t.amount, date=t.date, confidence=t.confidence)
        for t in ex.transactions
    ]
    # Must match readback(): it asks for a missing price, or else asks "is this right?".
    complete = all(missing_question(t) is None for t in ex.transactions)
    reply = readback(ex) if ex.transactions else ""
    context = conversation_context(ex, reply) if ex.transactions else ""
    return Understanding(intent=ex.intent, transactions=txs, reply=reply,
                         complete=complete, context=context)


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


async def add_transaction(tx: Transaction) -> None:
    """
    Save an AI-extracted transaction as pending.

    The founder's WhatsApp number is resolved to their
    database UUID, and their business is selected.
    """

    # 1. Resolve founder and business
    result = get_default_business(tx.founder_id)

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
    return save_transaction(
        business_id=business_id,
        founder_id=founder_id,
        data=data,
    )


async def confirm_transaction(transaction_id, business_id, founder_id):
    """Confirm a pending transaction using the founder's WhatsApp number."""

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


async def reject_transaction(transaction_id, business_id, founder_id):
    """Reject a pending transaction using the founder's WhatsApp number."""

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

async def get_pending_transactions(founder_phone: str):
    """Retrieve pending transactions for a founder."""

    result = get_default_business(founder_phone)

    if result["status"] != "selected":
        raise ValueError("Could not resolve founder's business.")

    founder_id = result["founder"][0]
    business_id = result["business"][0]

    transactions = fetch_pending_transactions(
        business_id=business_id,
        founder_id=founder_id,
    )

    return transactions