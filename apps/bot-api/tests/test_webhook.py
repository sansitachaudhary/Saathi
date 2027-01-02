
import json
from pathlib import Path
import pytest
from app.whatsapp.client import OUTBOX


FIX = Path(__file__).parent / "fixtures"

import pytest


@pytest.fixture(autouse=True)
def mock_whatsapp_inbox(monkeypatch):
    from app.api import webhook

    seen = set()

    def fake_claim(message_id, wa_id, payload):
        if message_id in seen:
            return False
        seen.add(message_id)
        return True

    monkeypatch.setattr(webhook, "claim_message", fake_claim)
    monkeypatch.setattr(webhook, "mark_processed", lambda message_id: None)
    monkeypatch.setattr(
        webhook,
        "mark_failed",
        lambda message_id, error: None,
    )
    
# Mock database insertion for webhook tests.
async def fake_add_transaction(tx):
    return ("test-transaction-id", "test-business-id")


def test_verify_handshake_ok(client):
    r = client.get("/webhook", params={
        "hub.mode": "subscribe",
        "hub.verify_token": "saathi-verify-123",
        "hub.challenge": "abc",
    })

    assert r.status_code == 200
    assert r.text == "abc"


def test_verify_handshake_wrong_token(client):
    r = client.get("/webhook", params={
        "hub.mode": "subscribe",
        "hub.verify_token": "wrong",
        "hub.challenge": "abc",
    })

    assert r.status_code == 403


def test_text_message_gets_readback(client, monkeypatch):
    from app.services import interfaces

    monkeypatch.setattr(
        interfaces,
        "add_transaction",
        fake_add_transaction,
    )

    payload = json.loads((FIX / "text_message.json").read_text())
    r = client.post("/webhook", json=payload)

    assert r.status_code == 200
    assert OUTBOX[0]["to"] == "919999999999"
    assert "Maine likha" in OUTBOX[0]["body"]


def test_voice_reply_sent_when_enabled(client, monkeypatch):
    from app.config import settings
    from app.services import interfaces

    monkeypatch.setattr(settings, "voice_replies", True)
    monkeypatch.setattr(
        interfaces,
        "add_transaction",
        fake_add_transaction,
    )

    payload = json.loads((FIX / "audio_message.json").read_text())
    client.post("/webhook", json=payload)

    assert "Maine likha" in OUTBOX[0]["body"]
    assert OUTBOX[1]["type"] == "audio"


def test_silent_voice_note_asks_again(client, monkeypatch):
    from app.services import interfaces

    async def silent(*args, **kwargs):
        raise interfaces.NoSpeech()

    monkeypatch.setattr(interfaces, "transcribe", silent)

    payload = json.loads((FIX / "audio_message.json").read_text())
    client.post("/webhook", json=payload)

    assert OUTBOX[0]["body"] == interfaces.UNCLEAR_REPLY


def test_audio_message_acknowledged(client, monkeypatch):
    from app.services import interfaces

    monkeypatch.setattr(
        interfaces,
        "add_transaction",
        fake_add_transaction,
    )

    payload = json.loads((FIX / "audio_message.json").read_text())
    client.post("/webhook", json=payload)

    assert "Maine likha" in OUTBOX[0]["body"]


def test_duplicate_webhook_is_ignored(client):
    payload = json.loads((FIX / "text_message.json").read_text())

    client.post("/webhook", json=payload)
    client.post("/webhook", json=payload)

    assert len(OUTBOX) == 1


def test_failure_sends_fallback(client, monkeypatch):
    from app.services import interfaces

    async def boom(*args, **kwargs):
        raise RuntimeError("stt down")

    monkeypatch.setattr(interfaces, "transcribe", boom)

    payload = json.loads((FIX / "audio_message.json").read_text())
    client.post("/webhook", json=payload)

    assert "Kuch gadbad" in OUTBOX[0]["body"]