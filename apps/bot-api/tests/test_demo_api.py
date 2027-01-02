import base64

import httpx
import pytest

from app.config import settings
from app.services import (
    demo_ledger,
    business_flow,
    interfaces as ai,
    router,
    chat_pdf,
)
from app.services.conversation_state import clear_state, get_state
from app.whatsapp import client as wa


KEY = {"X-Demo-Key": "test-key"}
A = "web-visitor-a"
B = "web-visitor-b"


@pytest.fixture
def demo(client, monkeypatch):

    monkeypatch.setattr(settings, "demo_api_key", "test-key")
    monkeypatch.setattr(settings, "dry_run", False)
    monkeypatch.setattr(settings, "voice_replies", True)

    async def no_network(*args, **kwargs):
        pytest.fail("Unexpected WhatsApp request")

    monkeypatch.setattr(httpx.AsyncClient, "post", no_network)

    def no_database(*args, **kwargs):
        pytest.fail("Demo attempted to access founder database")

    for name in (
        "get_default_business",
        "save_transaction",
        "fetch_transactions",
        "fetch_pending_transactions",
        "confirm_saved_transaction",
        "reject_saved_transaction",
        "generate_weekly_report",
    ):
        monkeypatch.setattr(ai, name, no_database)

    monkeypatch.setattr(chat_pdf, "get_connection", no_database)

    async def understand(text, founder_id, last_readback=None):

        if text.startswith("sold"):

            tx = ai.Transaction(
                founder_id=founder_id,
                type="sale",
                item="notebook",
                amount=500,
            )

            return ai.Understanding(
                intent="transaction",
                transactions=[tx],
                reply="सही है?",
            )

        if "business" in text:

            return ai.Understanding(
                intent="start_business",
                reply="",
                business_idea="notebooks",
            )

        return ai.Understanding(intent="question", reply="")

    monkeypatch.setattr(ai, "understand", understand)

    def cleanup():

        for session in (A, B, "919999999999"):

            key = ai.DEMO_PREFIX + session

            demo_ledger.discard(key)
            clear_state(key)

            for store in (
                router._history,
                router._context,
                router._waiting,
                router._asked,
            ):
                store.pop(key, None)

    def say(message, session=A):

        response = client.post(
            "/api/demo/message",
            headers=KEY,
            json={"session_id": session, "message": message},
        )

        assert response.status_code == 200
        assert response.json()["success"]

        return response.json()["replies"]

    cleanup()

    try:
        yield say
    finally:
        cleanup()


def test_off_without_a_key_and_wrong_key_refused(client, monkeypatch):

    body = {"session_id": A, "message": "hi"}

    assert client.post("/api/demo/message", json=body).status_code == 404

    monkeypatch.setattr(settings, "demo_api_key", "test-key")

    assert client.post("/api/demo/message", json=body).status_code == 403


@pytest.mark.parametrize("body", [
    {"session_id": A, "message": "  "},
    {"session_id": A, "message": "x" * 501},
    {"session_id": "short", "message": "hi"},
    {"session_id": "+919999999999", "message": "hi"},
    {},
])
def test_bad_requests_are_refused(demo, client, body):

    assert client.post(
        "/api/demo/message",
        headers=KEY,
        json=body,
    ).status_code == 422


def test_sale_is_confirmed_in_demo_ledger_only(demo):

    assert demo("sold notebooks 500") == [
        {"text": "सही है?", "buttons": ["Haan", "Nahi"]}
    ]

    assert demo("Haan")[0]["text"].startswith("लिख लिया")
    assert len(demo_ledger.read("demo:" + A, "confirmed")) == 1

    demo("Haan")

    assert len(demo_ledger.read("demo:" + A, "confirmed")) == 1
    assert wa.OUTBOX == []


def test_phone_as_session_does_not_access_founder(demo):

    demo("sold notebooks 500", session="919999999999")

    assert len(
        demo_ledger.read("demo:919999999999", "pending")
    ) == 1


def test_visitors_cannot_confirm_each_others_entries(demo):

    demo("sold notebooks 500", A)

    assert "pending transaction nahi" in demo("Haan", B)[0]["text"]
    assert len(demo_ledger.read("demo:" + A, "pending")) == 1


def test_pdf_reports_are_isolated(demo, monkeypatch):

    seen = []
    render = chat_pdf.weekly_pdf

    def capture(summary, demo=False):

        assert demo

        seen.append(summary["total_sales"])

        return render(summary, demo)

    monkeypatch.setattr(chat_pdf, "weekly_pdf", capture)

    demo("sold notebooks 500", A)
    demo("Haan", A)

    demo("sold notebooks 500", A)
    demo("Nahi", A)

    for visitor in (A, B):

        pdf = demo("weekly pdf", visitor)[0]

        assert pdf["filename"] == "saathi-weekly.pdf"

        assert base64.b64decode(
            pdf["pdf_base64"],
            validate=True,
        ).startswith(b"%PDF")

    assert seen == [500, 0]
    assert wa.OUTBOX == []

def test_known_money_is_not_asked_again(demo):

    assert demo("notebook business with ₹10,000")[0]["text"] == (
        business_flow.QUESTIONS["place"]
    )

    assert demo("Delhi")[0]["text"] == (
        business_flow.QUESTIONS["skills"]
    )

    plan = demo("I can sell")

    assert len(plan) == 3

    assert "*" not in plan[0]["text"]

    assert plan[1]["filename"] == "saathi-business-plan.pdf"

    assert plan[1]["pdf_base64"].startswith("JVBERi0")

    assert business_flow.ASK_STARTUP in plan[2]["text"]
    
def test_question_during_plan(demo, monkeypatch):

    seen = []

    async def answer(text, history):
        seen.append(history)
        return "Start small."

    monkeypatch.setattr(ai, "answer_question", answer)

    demo("notebook business with ₹10,000")

    assert demo("How much should I invest?")[0]["text"] == (
        "Start small.\n\n" + business_flow.QUESTIONS["place"]
    )

    assert "₹10,000" in seen[0]

    assert demo("Delhi")[0]["text"] == business_flow.QUESTIONS["skills"]


def test_sale_during_plan(demo, monkeypatch):

    async def understand(text, founder_id, last_readback=None):

        tx = ai.Transaction(
            founder_id=founder_id,
            type="sale",
            item="notebook",
            amount=500,
        )

        return ai.Understanding(
            intent="transaction",
            transactions=[tx],
            reply="सही है?",
        )

    demo("notebook business")

    monkeypatch.setattr(ai, "understand", understand)

    assert demo("Today I sold 10 notebooks for 500")[0]["text"] == "सही है?"

    assert get_state(ai.DEMO_PREFIX + A).flow == "idle"


@pytest.mark.parametrize("text,money", [
    ("a shop with ₹10,000", "₹10,000"),
    ("Rs 5 lakh hai", "Rs 5 lakh"),
    ("10000 rupaye se papad", "10000 rupay"),
    ("10 हज़ार रुपये हैं", "10 हज़ार रुप"),
    ("40 packet", ""),
    ("₹10 or ₹20", ""),
])
def test_money_in(text, money):

    assert business_flow.money_in(text) == money


def test_replies_follow_the_chosen_language(demo, client, monkeypatch):
    async def in_language(texts, language):
        return [f"{language}:{t}" for t in texts]
    monkeypatch.setattr(ai, "in_language", in_language)
    body = {"session_id": A, "message": "mentor chahiye"}
    plain = client.post("/api/demo/message", json=body, headers=KEY).json()["replies"]
    clear_state("demo:" + A)
    english = client.post("/api/demo/message", json={**body, "language": "en"}, headers=KEY).json()["replies"]
    clear_state("demo:" + A)
    assert [r["text"] for r in english] == ["en:" + r["text"] for r in plain]
    assert client.post("/api/demo/message", json={**body, "language": "xx"}, headers=KEY).status_code == 422


def test_demo_cannot_submit_real_mentor_requests(demo, monkeypatch):

    def forbidden(*args, **kwargs):
        pytest.fail("Demo attempted a real mentor referral")

    monkeypatch.setattr(router, "handle_mentor_flow", forbidden)

    reply = demo("mentor")[0]["text"]

    assert "registered WhatsApp" in reply


def test_demo_expiry_clears_conversation_history(demo, monkeypatch):

    start = demo_ledger.monotonic()

    monkeypatch.setattr(demo_ledger, "monotonic", lambda: start)

    demo("sold notebooks 500", A)

    key = ai.DEMO_PREFIX + A

    assert router._waiting[key]

    monkeypatch.setattr(
        demo_ledger,
        "monotonic",
        lambda: start + demo_ledger.TTL + 1,
    )

    demo("weekly pdf", B)

    assert key not in router._waiting
    assert key not in router._history
    assert not demo_ledger.read(key, "pending")



def test_set_replies_are_readable_hindi():
    for reply in (ai.UNCLEAR_REPLY, ai.BUSY_REPLY, ai.TELL_ME_REPLY):
        assert "\u0900" <= reply[0] <= "\u097f"
