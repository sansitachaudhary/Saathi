"""Hindi read-backs and follow-up questions, built in code (not by the model) so the
numbers she hears are exactly the numbers we save. Style follows
docs/conversation-flows/03-digital-khata.md: max 2 short sentences, one question."""
import json
from datetime import date as Date, timedelta
from typing import Optional

from saathi_ai.item_names import is_total_sales
from saathi_ai.models import Extraction, ExtractedTransaction

ENTRIES_MARKER = "Entries so far: "

UNCLEAR = "आवाज़ साफ़ नहीं आई। एक बार फिर बोलिए?"
SAVED = "लिख लिया। कल की बिक्री भी बताना।"


def _num(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def _day_word(iso: str, today: Date) -> str:
    try:
        d = Date.fromisoformat(iso)
    except ValueError:
        return ""
    if d == today:
        return "आज"
    if d == today - timedelta(days=1):
        return "कल"
    year = f"/{d.year}" if d.year != today.year else ""
    return f"{d.day}/{d.month}{year} को"


def missing_question(tx: ExtractedTransaction) -> Optional[str]:
    """The one question to ask if this entry can't be saved yet, else None."""
    if tx.amount is not None:
        return None
    if is_total_sales(tx):
        return "कितने की बिक्री हुई?"
    if tx.type == "sale":
        if tx.quantity is not None and tx.unit_price is None:
            return f"एक {tx.item_hi} कितने का बिका?"
        return f"{tx.item_hi} कितने का बिका?"
    return f"{tx.item_hi} कितने का लिया?"


def _describe(tx: ExtractedTransaction, today: Date) -> str:
    day = _day_word(tx.date, today)
    lead = f"{day} " if day else ""
    if is_total_sales(tx):
        return f"{lead}{_num(tx.amount)} रुपये की बिक्री हुई"
    if tx.type == "sale":
        qty = f"{_num(tx.quantity)} " if tx.quantity is not None else ""
        s = f"{lead}{qty}{tx.item_hi} बिके"
        if tx.quantity is not None and tx.unit_price is not None:
            s += f", {_num(tx.unit_price)} रुपये का एक"
        if tx.amount is not None:
            s += f", कुल {_num(tx.amount)} रुपये"
        return s
    qty = f" {_num(tx.quantity)} {tx.unit or ''}".rstrip() if tx.quantity is not None else ""
    amount = f", खर्च {_num(tx.amount)} रुपये" if tx.amount is not None else ""
    return f"{lead}{tx.item_hi}{qty}{amount}".strip()


def readback(extraction: Extraction, today: Optional[Date] = None) -> str:
    """What Saathi says back. Asks for a missing price first; otherwise reads every entry back."""
    today = today or Date.today()
    txs = extraction.transactions
    if not txs:
        return UNCLEAR
    for tx in txs:
        q = missing_question(tx)
        if q:
            return q
    body = " और ".join(_describe(tx, today) for tx in txs)
    return f"मैंने लिखा: {body}। क्या ये सही है?"


def conversation_context(extraction: Extraction, reply: str) -> str:
    """What to pass as last_readback with her next message: Saathi's words plus the exact
    entries, so a follow-up keeps the item, quantity, price and date already given."""
    return f"{reply}\n{ENTRIES_MARKER}{extraction.model_dump_json(include={'transactions'})}"


def keep_item_names(extraction: Extraction, context: Optional[str]) -> None:
    """Reuse the Hindi item names from the earlier entries. The model sometimes garbles
    item_hi when repeating an entry, and she would hear the garbled word."""
    _, found, entries = (context or "").rpartition(ENTRIES_MARKER)
    if not found:
        return
    try:
        earlier = json.loads(entries)["transactions"]
        names = {t["item"]: t["item_hi"] for t in earlier}
    except (ValueError, KeyError, TypeError):
        return
    for tx in extraction.transactions:
        tx.item_hi = names.get(tx.item, tx.item_hi)


def readback_roman(extraction: Extraction) -> str:
    """Short Roman-script version for logs and the bot's existing tests."""
    return "; ".join(
        f"{t.type} {_num(t.quantity) if t.quantity is not None else ''} {t.item} "
        f"{'₹' + _num(t.amount) if t.amount is not None else ''}".replace("  ", " ").strip()
        for t in extraction.transactions
    )
