"""Offline tests: a fake client stands in for Gemini, so no key or network needed."""
from datetime import date
from types import SimpleNamespace

import pytest
from google.genai import errors as genai_errors

from saathi_ai import Extraction, ExtractionError, extract
from saathi_ai.extract import MODEL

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
