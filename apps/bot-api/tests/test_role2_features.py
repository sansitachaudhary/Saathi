"""Bill photos, the weekly report and Business-in-a-Box through the router."""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.jobs.weekly_report import send_reports
from app.schemas.messages import IncomingMessage
from app.services import business_flow, router
from app.services import interfaces as ai
from app.services.conversation_state import clear_state, get_state
from app.whatsapp.client import OUTBOX

pytestmark = pytest.mark.asyncio
WA = "918888888888"


@pytest.fixture(autouse=True)
def clean():
    def reset():
        for memory in (router._context, router._waiting, router._asked):
            memory.clear()
        clear_state(WA)
    reset()
    yield
    reset()


async def say(text=None, **kw):
    kw = kw or {"type": "text", "text": text}
    await router.handle_message(IncomingMessage(wa_id=WA, message_id="m", **kw))
    return OUTBOX[-1]["body"]


def understands(monkeypatch, u):
    async def understand(text, founder_id, last_readback=None):
        return u
    monkeypatch.setattr(ai, "understand", understand)


# ---------- Bill photos ----------

async def test_bill_total_is_read_back_and_saved_as_pending(monkeypatch):
    entry = ai.Transaction(founder_id=WA, type="expense", item="atta", amount=512)
    saved = []

    async def read_bill(image, mime, founder_id):
        return ai.Understanding(intent="transaction", transactions=[entry], reply="512?")

    async def add_transaction(tx):
        saved.append(tx)
        return ("id-1", "b")

    monkeypatch.setattr(ai, "read_bill", read_bill)
    monkeypatch.setattr(ai, "add_transaction", add_transaction)

    assert await say(type="image", media_id="x") == "512?"
    assert OUTBOX[-1]["buttons"] == ["Haan", "Nahi"]
    assert saved == [entry]


@pytest.mark.parametrize("result", ["unreadable", "down"])
async def test_bill_that_cannot_be_read_saves_nothing(monkeypatch, result):
    saathi_ai = pytest.importorskip("saathi_ai")
    monkeypatch.setattr(ai.settings, "use_real_ai", True)

    async def read_bill(*a, **kw):
        if result == "down":
            raise saathi_ai.ExtractionError("429")
        return None

    monkeypatch.setattr(saathi_ai, "read_bill", read_bill)
    expected = saathi_ai.UNREADABLE_BILL if result == "unreadable" else ai.BUSY_REPLY
    assert await say(type="image", media_id="x") == expected


# ---------- Weekly report ----------

@pytest.fixture
def ledger(monkeypatch):
    pytest.importorskip("saathi_ai")
    monkeypatch.setattr(ai.settings, "use_real_ai", True)
    today = date.today()

    def row(kind, amount, item, day=today, status="confirmed"):
        return ("id", "b", kind, Decimal(amount), None, item, day, status, "manual", None, None)

    rows = [row("income", "900.00", "papad"), row("expense", "300.00", "atta"),
            row("income", "5000.00", "papad", status="pending"),
            row("income", "7000.00", "papad", status="rejected"),
            row("income", "8000.00", "papad", day=today - timedelta(days=30))]
    monkeypatch.setattr(ai, "get_default_business", lambda phone: {
        "status": "selected" if phone == WA else "not_found", "founder": ("f",), "business": ("b",)})
    monkeypatch.setattr(ai, "generate_weekly_report", lambda **kw: None)
    monkeypatch.setattr(ai, "fetch_transactions", lambda business_id, founder_id: rows)


async def test_weekly_report_on_request_counts_only_confirmed_entries(monkeypatch, ledger):
    understands(monkeypatch, ai.Understanding(intent="weekly_report", reply=""))
    assert (await say("is hafte ka hisaab")).startswith("इस हफ्ते बिक्री 900 रुपये, खर्च 300 रुपये।")


async def test_weekly_job_continues_after_a_failure(ledger):
    assert await send_reports(["910000000000", WA]) == 1
    assert [m["to"] for m in OUTBOX] == [WA]


# ---------- Business-in-a-Box ----------

@pytest.fixture
def business(monkeypatch):
    pytest.importorskip("saathi_ai")
    understands(monkeypatch, ai.Understanding(intent="start_business", reply="", business_idea="papad"))


async def to_numbers(money="5000"):
    for text in ("papad ka kaam shuru karna hai", "Bhopal", money, "belan hai"):
        reply = await say(text)
    return reply


async def test_plan_then_break_even_from_her_numbers(business):
    assert await say("papad ka kaam shuru karna hai") == business_flow.QUESTIONS["place"]
    assert await say("Bhopal") == business_flow.QUESTIONS["money"]
    assert await say("5000") == business_flow.QUESTIONS["skills"]
    assert business_flow.ASK_STARTUP in await say("belan hai")
    assert OUTBOX[-3]["body"] == "Plan: papad"

    assert OUTBOX[-2]["type"] == "document"

    assert OUTBOX[-2]["filename"] == "saathi-business-plan.pdf"

    assert OUTBOX[-2]["to"] == WA
    await say("3000 rupaye")
    await say("6")
    reply = await say("10")
    assert "750 बिकने पर" in reply and "अनुमान" in reply and "कल का काम: kal ka kaam" in reply
    assert get_state(WA).flow == "idle"


async def test_asks_for_the_idea_if_she_did_not_say_it(monkeypatch):
    understands(monkeypatch, ai.Understanding(intent="start_business", reply=""))
    assert await say("naya kaam karna hai") == business_flow.QUESTIONS["idea"]


async def test_warns_when_cost_is_above_her_money_and_price_below_cost(business):
    await to_numbers()
    assert "कम सामान" in await say("8000")
    assert await say("shayad") == business_flow.ASK_AGAIN
    await say("10")
    assert "कुछ नहीं बचेगा" in await say("9")
    assert "4000 बिकने पर" in await say("12")


async def test_not_knowing_prices_still_ends_with_a_task(business):
    await to_numbers()
    assert "कल का काम" in await say("pata nahi")
    assert get_state(WA).flow == "idle"


async def test_plan_can_be_retried_when_the_ai_is_down(business, monkeypatch):
    working = ai.make_business_plan

    async def down(*a):
        return None

    monkeypatch.setattr(ai, "make_business_plan", down)
    assert await to_numbers() == ai.BUSY_REPLY
    monkeypatch.setattr(ai, "make_business_plan", working)
    assert business_flow.ASK_STARTUP in await say("belan hai")


async def test_cancel_and_mentor_leave_the_flow(business):
    await say("start")
    await say("cancel")
    assert get_state(WA).flow == "idle"
    await say("start")
    await say("mujhe mentor chahiye")
    assert get_state(WA).flow == "mentor"
