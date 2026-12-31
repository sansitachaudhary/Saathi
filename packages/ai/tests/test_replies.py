from datetime import date

from saathi_ai import Extraction, ExtractedTransaction, readback, UNCLEAR

TODAY = date(2026, 12, 21)


def tx(**kw):
    base = dict(type="sale", item="packet", item_hi="पैकेट", date="2026-12-21", confidence=0.9)
    base.update(kw)
    return ExtractedTransaction(**base)


def ex(*txs, intent="transaction"):
    return Extraction(intent=intent, transactions=list(txs), needs_clarification=False)


def test_sale_missing_price_asks_unit_price():
    assert readback(ex(tx(quantity=40)), TODAY) == "एक पैकेट कितने का बिका?"


def test_sale_with_price_reads_back_total():
    out = readback(ex(tx(quantity=40, unit_price=10, amount=400)), TODAY)
    assert out == "मैंने लिखा: आज 40 पैकेट बिके, 10 रुपये का एक, कुल 400 रुपये। क्या ये सही है?"


def test_expense_reads_back_amount():
    out = readback(ex(tx(type="expense", item="atta", item_hi="आटा", amount=500)), TODAY)
    assert out == "मैंने लिखा: आज आटा, खर्च 500 रुपये। क्या ये सही है?"


def test_expense_missing_amount_asks():
    assert readback(ex(tx(type="expense", item="atta", item_hi="आटा")), TODAY) == "आटा कितने का लिया?"


def test_yesterday_and_two_entries_read_together():
    out = readback(ex(
        tx(quantity=25, unit_price=12, amount=300, date="2026-12-20"),
        tx(type="expense", item="masala", item_hi="मसाला", quantity=2, unit="kg", amount=300),
    ), TODAY)
    assert out.startswith("मैंने लिखा: कल 25 पैकेट बिके")
    assert " और आज मसाला 2 kg, खर्च 300 रुपये" in out


def test_decimal_amounts_keep_paise():
    out = readback(ex(tx(type="expense", item="dhaga", item_hi="धागा", amount=37.5)), TODAY)
    assert "37.5 रुपये" in out


def test_no_transactions_is_unclear():
    assert readback(ex(intent="transaction"), TODAY) == UNCLEAR


def test_total_sales_without_a_product():
    out = readback(ex(tx(item="bikri", item_hi="बिक्री", amount=5000)), TODAY)
    assert out == "मैंने लिखा: आज 5000 रुपये की बिक्री हुई। क्या ये सही है?"
    assert readback(ex(tx(item="bikri", item_hi="बिक्री")), TODAY) == "कितने की बिक्री हुई?"
