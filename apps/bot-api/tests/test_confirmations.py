"""Ledger confirmations and follow-ups: "saved" must only ever be said after saving."""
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
    return ai.Transaction(founder_id=WA, type="sale", item="packet", quantity=quantity, amount=amount)


def sale(quantity=40, amount=400, intent="transaction"):
    return ai.Understanding(intent=intent, transactions=[tx(quantity, amount)],
                            reply="सही है?", context=f"context-{quantity}")


@pytest.fixture
def bot(monkeypatch):
    """Scripted AI plus a list standing in for the ledger."""
    class Bot:
        replies = {}
        saved = []
        contexts = []

        async def say(self, text):
            await router.handle_message(
                IncomingMessage(wa_id=WA, message_id="m", type="text", text=text))
            return OUTBOX[-1]["body"]

    b = Bot()
    b.replies, b.saved, b.contexts = {"sale": sale()}, [], []

    async def understand(text, founder_id, last_readback=None):
        b.contexts.append(last_readback)
        return b.replies[text]

    async def add_transaction(entry):
        b.saved.append(entry)

    monkeypatch.setattr(ai, "understand", understand)
    monkeypatch.setattr(ai, "add_transaction", add_transaction)

    def reset():
        router._pending.clear()
        router._context.clear()
        clear_state(WA)

    reset()
    yield b
    reset()


@pytest.mark.parametrize("text", [
    "Haan", "haan.", "हाँ", "हां", "हाँ।", "ji", "जी हाँ", "haan ji", "haan sahi hai",
    "theek hai", "ठीक है", "OK", "👍",
])
async def test_every_plain_yes_saves(bot, text):
    await bot.say("sale")
    assert bot.saved == []
    assert SAVED in await bot.say(text)
    assert bot.saved == [tx()]


@pytest.mark.parametrize("text", ["Nahi", "नहीं", "nahi ji", "galat hai"])
async def test_every_plain_no_drops_the_entry(bot, text):
    await bot.say("sale")
    assert SAVED not in await bot.say(text)
    bot.replies["yes"] = ai.Understanding(intent="confirm_yes", reply="")
    assert SAVED not in await bot.say("yes")
    assert bot.saved == []


@pytest.mark.parametrize("text", ["nahi, 14 packet", "sahi nahi hai", "haan 14 packet", "hai", "", "10 rupaye"])
async def test_anything_more_than_yes_or_no_goes_to_the_ai(text):
    assert parse_confirmation(text) is None


async def test_yes_recognised_only_by_the_ai_also_saves(bot):
    bot.replies["haan likh lo"] = ai.Understanding(intent="confirm_yes", reply="")
    await bot.say("sale")
    assert SAVED in await bot.say("haan likh lo")
    assert bot.saved == [tx()]


async def test_yes_with_nothing_waiting_does_not_claim_saved(bot):
    bot.replies["haan"] = ai.Understanding(intent="confirm_yes", reply="")
    assert SAVED not in await bot.say("haan")
    assert bot.saved == []


async def test_failed_save_is_not_claimed_and_can_be_retried(bot, monkeypatch):
    working = ai.add_transaction

    async def broken(entry):
        raise RuntimeError("db down")

    await bot.say("sale")
    monkeypatch.setattr(ai, "add_transaction", broken)
    assert SAVED not in await bot.say("haan")
    monkeypatch.setattr(ai, "add_transaction", working)
    assert SAVED in await bot.say("haan")
    assert bot.saved == [tx()]


async def test_correction_replaces_the_entry(bot):
    bot.replies["nahi, 14 packet"] = sale(14, 140, intent="confirm_no")
    await bot.say("sale")
    await bot.say("nahi, 14 packet")
    assert bot.contexts == [None, "context-40"]
    await bot.say("haan")
    assert bot.saved == [tx(14, 140)]


async def test_incomplete_correction_cannot_save_the_old_entry(bot):
    unfinished = sale(14, None, intent="confirm_no")
    unfinished.complete = False
    bot.replies["nahi, 14"] = unfinished
    bot.replies["haan"] = ai.Understanding(intent="confirm_yes", reply="")
    await bot.say("sale")
    await bot.say("nahi, 14")
    assert SAVED not in await bot.say("haan")
    assert bot.saved == []


async def test_missing_price_answer_gets_the_earlier_entry_as_context(bot):
    unfinished = sale(40, None)
    unfinished.complete = False
    bot.replies["no price"] = unfinished
    bot.replies["10 rupaye"] = sale(40, 400)
    await bot.say("no price")
    await bot.say("10 rupaye")
    assert bot.contexts == [None, "context-40"]
    await bot.say("haan")
    assert bot.saved == [tx(40, 400)]
    # Saved entries must not leak into the next message.
    await bot.say("sale")
    assert bot.contexts[-1] is None


async def test_yes_inside_another_conversation_is_not_a_ledger_yes(bot, monkeypatch):
    await bot.say("sale")
    update_state(WA, flow="scheme", step="eligibility_question")
    monkeypatch.setattr(router, "handle_scheme_flow", lambda **kw: "scheme reply")
    assert await bot.say("haan") == "scheme reply"
    assert bot.saved == []


async def test_real_ai_mode_reply_and_complete_agree(monkeypatch):
    """If the read-back asks "is this right?", a yes must be able to save it."""
    saathi_ai = pytest.importorskip("saathi_ai")
    entry = {"type": "sale", "item": "packet", "item_hi": "पैकेट", "quantity": 40,
             "date": "2026-12-21", "confidence": 0.5}
    seen = {}

    async def extract(text, **kw):
        seen.update(kw)
        return saathi_ai.Extraction.model_validate(
            {"intent": "transaction", "needs_clarification": True, "transactions": [entry]})

    monkeypatch.setattr(saathi_ai, "extract", extract)
    monkeypatch.setattr(ai.settings, "use_real_ai", True)

    u = await ai.understand("x", WA, last_readback="earlier")
    assert seen["last_readback"] == "earlier"
    assert not u.complete and "कितने का बिका" in u.reply
    assert '"quantity":40' in u.context

    entry["amount"] = 400
    u = await ai.understand("x", WA)
    assert u.complete and "सही है" in u.reply
