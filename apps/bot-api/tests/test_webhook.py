import json
from pathlib import Path
from app.whatsapp.client import OUTBOX

FIX = Path(__file__).parent / "fixtures"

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

def test_text_message_gets_echo(client):
    payload = json.loads((FIX / "text_message.json").read_text())
    r = client.post("/webhook", json=payload)
    assert r.status_code == 200
    assert OUTBOX[0]["to"] == "919999999999"
    assert "aaj 40 packet bike" in OUTBOX[0]["body"]

def test_audio_message_acknowledged(client):
    payload = json.loads((FIX / "audio_message.json").read_text())
    client.post("/webhook", json=payload)
    assert "Maine likha" in OUTBOX[0]["body"]

def test_duplicate_webhook_is_ignored(client):
    payload = json.loads((FIX / "text_message.json").read_text())
    client.post("/webhook", json=payload)
    client.post("/webhook", json=payload)  # same message_id again
    assert len(OUTBOX) == 1

def test_failure_sends_fallback(client, monkeypatch):
    from app.services import interfaces

    async def boom(*args, **kwargs):
        raise RuntimeError("stt down")

    monkeypatch.setattr(interfaces, "transcribe", boom)
    payload = json.loads((FIX / "audio_message.json").read_text())
    client.post("/webhook", json=payload)
    assert "Kuch gadbad" in OUTBOX[0]["body"]