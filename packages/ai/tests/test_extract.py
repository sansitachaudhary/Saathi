"""Offline tests: a fake client stands in for Gemini, so no key or network needed."""
import asyncio
import sys
from datetime import date
from types import SimpleNamespace

import httpx2
import pytest
from google.genai import errors as genai_errors

from saathi_ai import Extraction, ExtractionError, conversation_context, extract
from saathi_ai.extract import BACKUP_MODEL, MODEL

GOOD = Extraction.model_validate({
    "intent": "transaction",
    "needs_clarification": False,
    "transactions": [{"type": "sale", "item": "packet", "item_hi": "पैकेट", "quantity": 40,
                      "unit_price": 10, "amount": 400, "date": "2026-12-21", "confidence": 0.95}],
})


class FakeClient:
    def __init__(self, text=GOOD.model_dump_json(), exc=None):
        self.calls = []

        async def generate_content(**kwargs):
            self.calls.append(kwargs)
            if exc:
                raise exc
            return SimpleNamespace(text=text)

        self.aio = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))


async def test_returns_parsed_output_and_sends_expected_request():
    client = FakeClient()
    out = await extract("aaj 40 packet bike 10 ka ek", today=date(2026, 12, 21),
                        last_readback="पिछला", client=client)
    assert out == GOOD
    call = client.calls[0]
    assert call["model"] == MODEL
    assert call["config"].response_mime_type == "application/json"
    assert call["config"].response_json_schema == Extraction.model_json_schema()
    assert "khata" in call["config"].system_instruction
    assert "today: 2026-12-21" in call["contents"]
    assert "पिछला" in call["contents"]
    assert "<message>\naaj 40 packet bike 10 ka ek\n</message>" in call["contents"]


@pytest.mark.parametrize("text", [None, "", "not json", '{"intent": "dance"}'])
async def test_unusable_output_raises(text):
    with pytest.raises(ExtractionError):
        await extract("x", client=FakeClient(text=text))


async def test_rate_limit_becomes_extraction_error():
    err = genai_errors.ClientError(429, {"error": {"code": 429, "message": "quota", "status": "RESOURCE_EXHAUSTED"}})
    with pytest.raises(ExtractionError, match="429"):
        await extract("x", client=FakeClient(exc=err))


def _server_error():
    return genai_errors.ServerError(503, {"error": {"code": 503, "message": "high demand", "status": "UNAVAILABLE"}})


class FlakyClient(FakeClient):
    """Fails with each given error in turn, then answers. "hang" never answers."""

    def __init__(self, *failures):
        super().__init__()
        failures = list(failures)

        async def generate_content(**kwargs):
            self.calls.append(kwargs)
            if failures:
                f = failures.pop(0)
                if f == "hang":
                    await asyncio.sleep(60)
                raise f
            return SimpleNamespace(text=GOOD.model_dump_json())

        self.aio.models.generate_content = generate_content


@pytest.fixture
def fast_retries(monkeypatch):
    module = sys.modules["saathi_ai.extract"]
    monkeypatch.setattr(module, "RETRY_DELAY_S", 0)
    monkeypatch.setattr(module, "TIMEOUT_S", 0.05)


async def test_overload_hang_then_success(fast_retries):
    client = FlakyClient(_server_error(), "hang")
    assert await extract("x", client=client) == GOOD
    assert len(client.calls) == 3


async def test_dropped_connection_is_retried(fast_retries):
    client = FlakyClient(httpx2.ConnectError("offline"))
    assert await extract("x", client=client) == GOOD


async def test_gives_up_after_three_attempts(fast_retries):
    client = FlakyClient(*[_server_error() for _ in range(5)])
    with pytest.raises(ExtractionError, match="503"):
        await extract("x", client=client)
    assert len(client.calls) == 3


async def test_rate_limit_switches_to_the_backup_model(fast_retries):
    err = genai_errors.ClientError(429, {"error": {"code": 429, "message": "quota", "status": "RESOURCE_EXHAUSTED"}})
    client = FlakyClient(err)
    assert await extract("x", client=client) == GOOD
    assert [c["model"] for c in client.calls] == [MODEL, BACKUP_MODEL]


async def test_both_limits_used_up_is_an_error(fast_retries):
    err = genai_errors.ClientError(429, {"error": {"code": 429, "message": "quota", "status": "RESOURCE_EXHAUSTED"}})
    client = FlakyClient(err, err)
    with pytest.raises(ExtractionError, match="429"):
        await extract("x", client=client)
    assert len(client.calls) == 2


async def test_last_attempt_uses_the_backup_model(fast_retries):
    client = FlakyClient(_server_error(), _server_error())
    assert await extract("x", client=client) == GOOD
    assert [c["model"] for c in client.calls] == [MODEL, MODEL, BACKUP_MODEL]


async def test_model_can_be_overridden():
    client = FakeClient()
    await extract("x", client=client, model="other-model")
    assert client.calls[0]["model"] == "other-model"


def test_conversation_context_carries_reply_and_entries():
    context = conversation_context(GOOD, "सही है?")
    assert "सही है?" in context
    assert '"unit_price":10' in context and "2026-12-21" in context


async def test_garbled_hindi_name_is_replaced_in_follow_ups():
    garbled = GOOD.model_copy(deep=True)
    garbled.transactions[0].item_hi = "डलल"
    client = FakeClient(text=garbled.model_dump_json())
    out = await extract("10 rupaye", last_readback=conversation_context(GOOD, "?"), client=client)
    assert out.transactions[0].item_hi == "पैकेट"
    # Without usable earlier entries, the plain name is used.
    for context in (None, "सही है?", "Entries so far: not json"):
        out = await extract("x", last_readback=context, client=client)
        assert out.transactions[0].item_hi == "पैकेट"
