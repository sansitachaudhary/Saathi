
"""Ledger confirmations and follow-ups using database-backed pending transactions."""

import pytest

from app.schemas.messages import IncomingMessage
from app.services import interfaces as ai
from app.services import router
from app.services.confirmation import parse_confirmation
from app.services.conversation_state import clear_state, update_state
from app.whatsapp.client import OUTBOX

pytestmark = pytest.mark.asyncio

WA = "919999999999"
SAVED = "लिख लिया"


def tx(quantity=40, amount=400):
    return ai.Transaction(
        founder_id=WA,
        type="sale",
        item="packet",
        quantity=quantity,
        amount=amount,
    )


def sale(quantity=40, amount=400, intent="transaction"):
    return ai.Understanding(
        intent=intent,
        transactions=[tx(quantity, amount)],
        reply="सही है?",
        context=f"context-{quantity}",
    )


@pytest.fixture
def bot(monkeypatch):
    """Mock AI and database-backed pending transaction operations."""

    class Bot:
        replies = {}
        saved = []
        confirmed = []
        rejected = []
        pending = []
        contexts = []

        async def say(self, text):
            await router.handle_message(
                IncomingMessage(
                    wa_id=WA,
                    message_id="m",
                    type="text",
                    text=text,
                )
            )
            return OUTBOX[-1]["body"]

    b = Bot()

    b.replies = {"sale": sale()}
    b.saved = []
    b.confirmed = []
    b.rejected = []
    b.pending = []
    b.contexts = []

    async def understand(text, founder_id, last_readback=None):
        b.contexts.append(last_readback)
        return b.replies[text]

    async def add_transaction(entry):
        b.saved.append(entry)
        transaction_id = f"tx-{len(b.saved)}"
        b.pending.append((transaction_id, "business-1"))

    async def get_pending_transactions(founder_id):
        return list(b.pending)

    async def confirm_transaction(transaction_id, business_id, founder_id):
        b.confirmed.append((transaction_id, business_id))
        b.pending = [
            entry for entry in b.pending
            if entry[0] != transaction_id
        ]

    async def reject_transaction(transaction_id, business_id, founder_id):
        b.rejected.append((transaction_id, business_id))
        b.pending = [
            entry for entry in b.pending
            if entry[0] != transaction_id
        ]

    monkeypatch.setattr(ai, "understand", understand)
    monkeypatch.setattr(ai, "add_transaction", add_transaction)
    monkeypatch.setattr(ai, "get_pending_transactions", get_pending_transactions)
    monkeypatch.setattr(ai, "confirm_transaction", confirm_transaction)
    monkeypatch.setattr(ai, "reject_transaction", reject_transaction)

    router._context.clear()
    clear_state(WA)

    yield b

    router._context.clear()
    clear_state(WA)


@pytest.mark.parametrize("text", [
    "Haan", "haan.", "हाँ", "हां", "हाँ।", "ji", "जी हाँ",
    "haan ji", "haan sahi hai", "theek hai", "ठीक है", "OK", "👍",
])
async def test_every_plain_yes_confirms_pending_transaction(bot, text):
    await bot.say("sale")

    assert bot.saved == [tx()]
    assert bot.confirmed == []

    reply = await bot.say(text)

    assert SAVED in reply
    assert len(bot.confirmed) == 1
    assert bot.pending == []


@pytest.mark.parametrize("text", [
    "Nahi", "नहीं", "nahi ji", "galat hai",
])
async def test_every_plain_no_rejects_pending_transaction(bot, text):
    await bot.say("sale")

    reply = await bot.say(text)

    assert SAVED not in reply
    assert len(bot.rejected) == 1
    assert bot.confirmed == []
    assert bot.pending == []


@pytest.mark.parametrize("text", [
    "nahi, 14 packet",
    "sahi nahi hai",
    "haan 14 packet",
    "hai",
    "",
    "10 rupaye",
])
async def test_anything_more_than_yes_or_no_goes_to_ai(text):
    assert parse_confirmation(text) is None


async def test_ai_confirm_yes_confirms_pending_transaction(bot):
    bot.replies["haan likh lo"] = ai.Understanding(
        intent="confirm_yes",
        reply="",
    )

    await bot.say("sale")
    reply = await bot.say("haan likh lo")

    assert SAVED in reply
    assert len(bot.confirmed) == 1
    assert bot.pending == []


async def test_ai_confirm_no_rejects_pending_transaction(bot):
    bot.replies["not correct"] = ai.Understanding(
        intent="confirm_no",
        reply="",
    )

    await bot.say("sale")
    await bot.say("not correct")

    assert bot.confirmed == []
    assert len(bot.rejected) == 1
    assert bot.pending == []


async def test_yes_with_nothing_waiting_does_not_claim_saved(bot):
    reply = await bot.say("haan")

    assert SAVED not in reply
    assert bot.saved == []
    assert bot.confirmed == []


async def test_failed_save_is_not_claimed_and_can_be_retried(bot, monkeypatch):
    working = ai.add_transaction

    async def broken(entry):
        raise RuntimeError("db down")

    monkeypatch.setattr(ai, "add_transaction", broken)

    reply = await bot.say("sale")

    assert SAVED not in reply
    assert bot.pending == []

    monkeypatch.setattr(ai, "add_transaction", working)

    await bot.say("sale")
    reply = await bot.say("haan")

    assert SAVED in reply
    assert len(bot.saved) == 1
    assert len(bot.confirmed) == 1


async def test_incomplete_transaction_is_not_saved(bot):
    unfinished = sale(40, None)
    unfinished.complete = False
    bot.replies["incomplete sale"] = unfinished

    await bot.say("incomplete sale")

    assert bot.saved == []
    assert bot.pending == []


async def test_missing_price_answer_gets_earlier_entry_as_context(bot):
    unfinished = sale(40, None)
    unfinished.complete = False

    bot.replies["no price"] = unfinished
    bot.replies["10 rupaye"] = sale(40, 400)

    await bot.say("no price")
    await bot.say("10 rupaye")

    assert bot.contexts == [None, "context-40"]
    assert len(bot.saved) == 1

    await bot.say("haan")

    assert len(bot.confirmed) == 1
    assert bot.pending == []


async def test_yes_inside_another_conversation_is_not_a_ledger_yes(bot, monkeypatch):
    await bot.say("sale")

    update_state(
        WA,
        flow="scheme",
        step="eligibility_question",
    )

    monkeypatch.setattr(
        router,
        "handle_scheme_flow",
        lambda **kw: "scheme reply",
    )

    reply = await bot.say("haan")

    assert reply == "scheme reply"
    assert bot.confirmed == []
    assert len(bot.pending) == 1


async def test_real_ai_mode_reply_and_complete_agree(monkeypatch):
    """Check that AI clarification and completion remain consistent."""

    saathi_ai = pytest.importorskip("saathi_ai")

    entry = {
        "type": "sale",
        "item": "packet",
        "item_hi": "पैकेट",
        "quantity": 40,
        "date": "2026-12-21",
        "confidence": 0.5,
    }

    seen = {}

    async def extract(text, **kw):
        seen.update(kw)
        return saathi_ai.Extraction.model_validate({
            "intent": "transaction",
            "needs_clarification": True,
            "transactions": [entry],
        })

    monkeypatch.setattr(saathi_ai, "extract", extract)
    monkeypatch.setattr(ai.settings, "use_real_ai", True)

    u = await ai.understand("x", WA, last_readback="earlier")

    assert seen["last_readback"] == "earlier"
    assert not u.complete
    assert "कितने का बिका" in u.reply
    assert '"quantity":40' in u.context

    entry["amount"] = 400
    u = await ai.understand("x", WA)

    assert u.complete
    assert "सही है" in u.reply
