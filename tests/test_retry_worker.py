import pytest

from app.services import retry_worker


@pytest.mark.asyncio
async def test_retry_success(monkeypatch):
    payload = {
        "entry": [{
            "changes": [{
                "field": "messages",
                "value": {
                    "messages": [{
                        "id": "test_msg_001",
                        "from": "919999999999",
                        "type": "text",
                        "text": {"body": "Hello"}
                    }]
                }
            }]
        }]
    }

    monkeypatch.setattr(
        retry_worker,
        "get_retryable_messages",
        lambda: [{
            "message_id": "test_msg_001",
            "wa_id": "919999999999",
            "payload": payload,
            "attempts": 1
        }]
    )

    monkeypatch.setattr(retry_worker, "claim_message", lambda *args: True)

    processed = []
    failed = []

    async def fake_handle_message(msg, raise_errors=False):
        assert msg.text == "Hello"

    monkeypatch.setattr(retry_worker, "handle_message", fake_handle_message)
    monkeypatch.setattr(
        retry_worker, "mark_processed",
        lambda message_id: processed.append(message_id)
    )
    monkeypatch.setattr(
        retry_worker, "mark_failed",
        lambda message_id, error: failed.append(message_id)
    )

    await retry_worker.retry_failed_messages()

    assert processed == ["test_msg_001"]
    assert failed == []


@pytest.mark.asyncio
async def test_retry_failure(monkeypatch):
    payload = {
        "entry": [{
            "changes": [{
                "field": "messages",
                "value": {
                    "messages": [{
                        "id": "test_msg_002",
                        "from": "919999999999",
                        "type": "text",
                        "text": {"body": "Hello"}
                    }]
                }
            }]
        }]
    }

    monkeypatch.setattr(
        retry_worker,
        "get_retryable_messages",
        lambda: [{
            "message_id": "test_msg_002",
            "wa_id": "919999999999",
            "payload": payload,
            "attempts": 1
        }]
    )

    monkeypatch.setattr(retry_worker, "claim_message", lambda *args: True)

    failed = []

    async def fake_handle_message(msg, raise_errors=False):
        raise RuntimeError("Simulated processing failure")

    monkeypatch.setattr(retry_worker, "handle_message", fake_handle_message)
    monkeypatch.setattr(
        retry_worker, "mark_processed",
        lambda message_id: pytest.fail("Message should not be processed")
    )
    monkeypatch.setattr(
        retry_worker, "mark_failed",
        lambda message_id, error: failed.append(message_id)
    )

    await retry_worker.retry_failed_messages()

    assert failed == ["test_msg_002"]