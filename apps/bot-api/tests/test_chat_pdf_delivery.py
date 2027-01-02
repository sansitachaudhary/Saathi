import pytest

from app.config import settings
from app.services import chat_pdf
from app.whatsapp.client import OUTBOX, send_document
from app.whatsapp.security import verify_signature


@pytest.mark.asyncio
async def test_document_dry_run():

    await send_document(
        "919999999999",
        "weekly.pdf",
        b"%PDF-test",
    )

    assert OUTBOX[-1]["type"] == "document"
    assert OUTBOX[-1]["filename"] == "weekly.pdf"


def test_weekly_pdf_webhook(client, monkeypatch):

    monkeypatch.setattr(
        settings,
        "whatsapp_app_secret",
        "",
    )

    monkeypatch.setattr(
        "app.api.webhook.claim_message",
        lambda *args, **kwargs: True,
    )

    def fake_report(phone):
        assert phone == "919999999999"
        return "weekly.pdf", b"%PDF-test"

    monkeypatch.setattr(chat_pdf, "_report", fake_report)

    payload = {
        "entry": [{
            "changes": [{
                "field": "messages",
                "value": {
                    "messages": [{
                        "id": "test-pdf-message",
                        "from": "919999999999",
                        "type": "text",
                        "text": {"body": "weekly pdf"},
                    }]
                },
            }]
        }]
    }

    response = client.post("/webhook", json=payload)

    assert response.status_code == 200
    assert OUTBOX[-1]["type"] == "document"


def test_live_webhook_rejects_unsigned_requests(monkeypatch):

    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "dry_run", False)
    monkeypatch.setattr(settings, "whatsapp_app_secret", "")

    assert verify_signature(b"test", None) is False
