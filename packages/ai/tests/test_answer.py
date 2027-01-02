import json

import pytest

from saathi_ai import ExtractionError, answer_question
from saathi_ai.answer import reply_language
from test_extract import FakeClient


async def test_answer_uses_the_conversation():
    client = FakeClient(text=json.dumps({"reply": " Start with 50 notebooks. "}))
    out = await answer_question("How many should I buy?", "Founder: notebook business", client=client)
    assert out == "Start with 50 notebooks."
    sent = client.calls[0]["contents"]
    assert "Founder: notebook business" in sent and "How many should I buy?" in sent


async def test_empty_answer_is_an_error():
    with pytest.raises(ExtractionError):
        await answer_question("hi", client=FakeClient(text=json.dumps({"reply": ""})))


@pytest.mark.parametrize("text,english", [
    ("What should my selling price be?", True), ("When will I break even?", True), ("Hello", True), ("Can you record today's sale?", True),
    ("kitna paisa lagana chahiye", False), ("selling price kitna rakhu", False), ("दाम कितना रखूँ?", False),
])
def test_reply_language(text, english):
    assert (reply_language(text) == "English") is english
