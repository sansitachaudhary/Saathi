import json

import pytest

from saathi_ai import ExtractionError, break_even, make_plan, parse_number, plan_text
from test_extract import FakeClient

PLAN = {"to_buy": ["आटा", "डिब्बे 200 रुपये"], "risks": ["बारिश: अंदर सुखाइए"],
        "registrations": ["fssai", "fssai"], "weeks": [["पाँच लोगों से पूछिए"], ["₹50 का नमूना", "नमूना बनाइए"], [], ["बेचिए"]]}


async def test_plan_has_no_prices_from_the_model():
    client = FakeClient(text=json.dumps(PLAN))
    plan = await make_plan("papad", "Bhopal", "5000", "belan", client=client)
    text = plan_text(plan)
    assert "रुप" not in text and "₹" not in text
    assert plan.registrations == ["fssai"]
    assert '"fssai" लिखिए' in text
    assert "Bhopal" in client.calls[0]["contents"]


async def test_empty_plan_is_an_error():
    with pytest.raises(ExtractionError):
        await make_plan("a", "b", "c", "d", client=FakeClient(text=json.dumps({**PLAN, "to_buy": []})))


@pytest.mark.parametrize("args,units", [((5000, 6, 10), 1250), ((100, 7, 10), 34), ((100, 10, 10), None),
                                        ((100, 12, 10), None), ((0.3, 0.1, 0.2), 3)])
def test_break_even(args, units):
    assert break_even(*args) == units


@pytest.mark.parametrize("text,number", [
    ("5000", 5000), ("₹5,000 hai", 5000), ("5 hazaar", 5000), ("5 hazaar 500", 5500), ("पाँच सौ रुपये", 500),
    ("12.5 rupaye", 12.5), ("dedh lakh", 150000), ("ढाई हज़ार", 2500), ("डेढ़ सौ", 150), ("१० रुपये", 10),
    ("do hazaar paanch sau", 2500), ("0", 0), ("हजार", 1000),
    ("pata nahi", None), ("", None), ("10 ya 12", None), ("10-12 rupaye", None), ("5 hazaar 6 hazaar", None),
])
def test_parse_number(text, number):
    assert parse_number(text) == number
