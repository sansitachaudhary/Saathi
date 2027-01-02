"""Demo Mode: the web chat gets the bot's real replies and nothing goes to WhatsApp."""
import httpx
import pytest

from app.config import settings
from app.services import business_flow, interfaces as ai, router
from app.services.conversation_state import clear_state, get_state
from app.whatsapp import client as wa

KEY = {"X-Demo-Key": "test-key"}
A, B = "web-visitor-a", "web-visitor-b"


@pytest.fixture
def demo(client, monkeypatch):
    """The demo endpoint with a fake ledger, and WhatsApp live but forbidden."""
    monkeypatch.setattr(settings, "demo_api_key", "test-key")
    monkeypatch.setattr(settings, "demo_founder_phone", "910000000000")
    monkeypatch.setattr(settings, "dry_run", False)
    monkeypatch.setattr(settings, "voice_replies", True)

    async def no_network(*a, **kw):
        raise AssertionError("Demo Mode must not call WhatsApp")
    monkeypatch.setattr(httpx.AsyncClient, "post", no_network)

    rows, phones = {}, set()

    def business(phone):
        phones.add(phone)
        return {"status": "selected", "founder": ("f1",), "business": ("b1",)}

    def save(business_id, founder_id, data):
        row = (f"tx{len(rows) + 1}", business_id, data["transaction_type"], data["amount"],
               data["quantity"], data["description"], None, "pending")
        rows[row[0]] = row
        return row

    def finish(status):
        def act(transaction_id, business_id, founder_id):
            rows[transaction_id] = rows[transaction_id][:-1] + (status,)
        return act

    monkeypatch.setattr(ai, "get_default_business", business)
    monkeypatch.setattr(ai, "save_transaction", save)
    monkeypatch.setattr(ai, "confirm_saved_transaction", finish("confirmed"))
    monkeypatch.setattr(ai, "reject_saved_transaction", finish("rejected"))
    monkeypatch.setattr(ai, "fetch_pending_transactions",
                        lambda **kw: [r for r in rows.values() if r[-1] == "pending"])

    async def understand(text, founder_id, last_readback=None):
        if text.startswith("sold"):
            tx = ai.Transaction(founder_id=founder_id, type="sale", item="notebook", amount=500)
            return ai.Understanding(intent="transaction", transactions=[tx], reply="सही है?")
        if "business" in text:
            return ai.Understanding(intent="start_business", reply="", business_idea="notebooks")
        return ai.Understanding(intent="question", reply="")
    monkeypatch.setattr(ai, "understand", understand)

    def say(message, session=A):
        r = client.post("/api/demo/message", headers=KEY, json={"session_id": session, "message": message})
        assert r.status_code == 200 and r.json()["success"]
        return r.json()["replies"]

    say.rows, say.phones = rows, phones
    yield say
    for session in (A, B):
        wa_id = ai.DEMO_PREFIX + session
        clear_state(wa_id)
        for store in (router._history, router._context, router._waiting, router._asked, ai._demo_entries):
            store.pop(wa_id, None)


def test_off_without_a_key_and_wrong_key_refused(client, monkeypatch):
    body = {"session_id": A, "message": "hi"}
    assert client.post("/api/demo/message", json=body).status_code == 404
    monkeypatch.setattr(settings, "demo_api_key", "test-key")
    assert client.post("/api/demo/message", json=body).status_code == 403


@pytest.mark.parametrize("body", [
    {"session_id": A, "message": "  "}, {"session_id": A, "message": "x" * 501},
    {"session_id": "short", "message": "hi"}, {"session_id": "+919999999999", "message": "hi"}, {},
])
def test_bad_requests_are_refused(demo, client, body):
    assert client.post("/api/demo/message", headers=KEY, json=body).status_code == 422


def test_sale_is_confirmed_in_the_demo_ledger_only(demo):
    assert demo("sold notebooks 500") == [{"text": "सही है?", "buttons": ["Haan", "Nahi"]}]
    assert demo("Haan")[0]["text"].startswith("लिख लिया")
    assert [r[-1] for r in demo.rows.values()] == ["confirmed"]
    demo("Haan")
    assert len(demo.rows) == 1
    assert demo.phones == {"910000000000"}
    assert wa.OUTBOX == []


def test_a_phone_number_as_session_does_not_reach_that_founder(demo):
    demo("sold notebooks 500", session="919999999999")
    assert demo.phones == {"910000000000"}


def test_visitors_cannot_confirm_each_others_entries(demo):
    demo("sold notebooks 500", A)
    assert "pending transaction nahi" in demo("Haan", B)[0]["text"]
    assert [r[-1] for r in demo.rows.values()] == ["pending"]


def test_known_money_is_not_asked_again(demo):
    assert demo("notebook business with ₹10,000")[0]["text"] == business_flow.QUESTIONS["place"]
    assert demo("Delhi")[0]["text"] == business_flow.QUESTIONS["skills"]
    plan = demo("I can sell")
    assert len(plan) == 2 and "*" not in plan[0]["text"]


def test_question_during_the_plan_is_answered_then_the_plan_continues(demo, monkeypatch):
    seen = []

    async def answer(text, history):
        seen.append(history)
        return "Start small."
    monkeypatch.setattr(ai, "answer_question", answer)
    demo("notebook business with ₹10,000")
    assert demo("How much should I invest?")[0]["text"] == f"Start small.\n\n{business_flow.QUESTIONS['place']}"
    assert "₹10,000" in seen[0]
    assert demo("Delhi")[0]["text"] == business_flow.QUESTIONS["skills"]


def test_sale_during_the_plan_goes_to_the_ledger(demo, monkeypatch):
    async def understand(text, founder_id, last_readback=None):
        tx = ai.Transaction(founder_id=founder_id, type="sale", item="notebook", amount=500)
        return ai.Understanding(intent="transaction", transactions=[tx], reply="सही है?")
    demo("notebook business")
    monkeypatch.setattr(ai, "understand", understand)
    assert demo("Today I sold 10 notebooks for 500")[0]["text"] == "सही है?"
    assert get_state(ai.DEMO_PREFIX + A).flow == "idle"


@pytest.mark.parametrize("text,money", [
    ("a shop with ₹10,000", "₹10,000"), ("Rs 5 lakh hai", "Rs 5 lakh"), ("10000 rupaye se papad", "10000 rupay"),
    ("10 हज़ार रुपये हैं", "10 हज़ार रुप"), ("40 packet", ""), ("₹10 or ₹20", ""),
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
