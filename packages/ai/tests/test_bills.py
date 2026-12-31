"""Offline tests for reading bill photos."""
import json
from datetime import date

import pytest

from saathi_ai import readback, read_bill
from test_extract import FakeClient

TODAY = date(2026, 12, 21)


def bill(**kw):
    return json.dumps({"readable": True, "type": "expense", "item": "atta", "item_hi": "आटा",
                       "total": 512.5, "date": "2026-12-19", **kw})


async def read(text):
    return await read_bill(b"jpeg", "image/jpeg", today=TODAY, client=FakeClient(text=text))


async def test_bill_becomes_one_entry_and_sends_the_photo():
    client = FakeClient(text=bill())
    out = await read_bill(b"jpeg", "image/jpeg; x=y", today=TODAY, client=client)
    photo = client.calls[0]["contents"][0].inline_data
    assert (photo.data, photo.mime_type) == (b"jpeg", "image/jpeg")
    assert len(out.transactions) == 1
    assert readback(out, TODAY) == "मैंने लिखा: 19/12 को आटा, खर्च 512.5 रुपये। क्या ये सही है?"


@pytest.mark.parametrize("answer", [
    bill(readable=False), bill(total=None), bill(total=0), bill(total=-5),
])
async def test_unclear_total_is_never_guessed(answer):
    assert await read(answer) is None


@pytest.mark.parametrize("printed", [None, "19/12/26", "2027-01-05"])
async def test_missing_bad_or_future_date_becomes_today(printed):
    out = await read(bill(date=printed))
    assert out.transactions[0].date == "2026-12-21"


async def test_paise_are_read_back_exactly():
    assert "12345.67 रुपये" in readback(await read(bill(total=12345.67)), TODAY)


async def test_old_bill_reads_back_the_year():
    out = await read(bill(date="2024-03-02"))
    assert "2/3/2024 को" in readback(out, TODAY)


# What Gemini really returned for a bill on 2026-12-31.
async def test_common_item_on_a_bill_uses_the_fixed_spelling():
    out = await read(bill(item="sweatshirt", item_hi="सुवेटशरी"))
    assert out.transactions[0].item_hi == "स्वेटशर्ट"


async def test_other_items_on_a_bill_keep_the_hindi_name():
    out = await read(bill(item="fabric and dupatta", item_hi="कपड़ा और दुपट्टा"))
    assert out.transactions[0].item_hi == "कपड़ा और दुपट्टा"


# On 2026-12-31 Gemini called the same photo an expense, then a sale.
async def test_bill_is_an_expense_whatever_the_model_says():
    out = await read(bill(type="sale"))
    assert out.transactions[0].type == "expense"
