"""Seams between the bot and the other roles.

Role 2 functions call packages/ai (Gemini) and packages/speech (Sarvam) when
USE_REAL_AI=true; otherwise they return fixed stub values so the bot runs and
tests pass with no keys. The packages are imported lazily so bot-api does not
depend on them in stub mode.
"""
import logging
from typing import Literal, Optional

from pydantic import BaseModel

from app.config import settings

log = logging.getLogger("saathi.interfaces")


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
    pass  # stub
