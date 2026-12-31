from datetime import date

from saathi_ai import weekly_message
from saathi_ai.weekly import NOTHING_LOGGED

WED, MON = date(2026, 12, 23), date(2026, 12, 21)
LAST_MON, LAST_FRI = date(2026, 12, 14), date(2026, 12, 18)


def e(kind, item, amount, day=MON):
    return {"type": kind, "item": item, "amount": amount, "date": day}


def test_nothing_this_week():
    assert weekly_message([e("sale", "packet", 400, LAST_MON)], WED) == NOTHING_LOGGED


def test_totals_and_best_seller():
    out = weekly_message([e("sale", "papad", 400), e("sale", "achar", 900), e("expense", "atta", 500)], WED)
    assert out.startswith("इस हफ्ते बिक्री 1300 रुपये, खर्च 500 रुपये।")
    assert "अचार से हुई, 900" in out


def test_spending_more_than_sales_comes_first():
    out = weekly_message([e("sale", "papad", 400), e("expense", "atta", 500), e("expense", "gas", 100)], WED)
    assert "200 रुपये ज़्यादा" in out and "सबसे बड़ा खर्च आटा रहा, 500" in out


def test_no_expenses_asks_for_them():
    assert "खर्च भी बताते" in weekly_message([e("sale", "papad", 400)], WED)


def test_rising_expense():
    out = weekly_message([e("sale", "papad", 2000), e("expense", "atta", 700),
                          e("expense", "atta", 500, LAST_MON)], WED)
    assert "पिछले हफ्ते से आटा 200 रुपये ज़्यादा" in out


def test_compares_only_the_same_days_last_week():
    rows = [e("sale", "papad", 900), e("expense", "atta", 100), e("expense", "atta", 100, LAST_MON),
            e("sale", "papad", 900, LAST_MON), e("sale", "papad", 5000, LAST_FRI)]
    assert "रुपये कम" not in weekly_message(rows, WED)
    assert "5000 रुपये कम" in weekly_message(rows, date(2026, 12, 27))


def test_large_amounts_are_not_shortened():
    assert "1234567 रुपये" in weekly_message([e("sale", "x", 1234567)], WED)
    assert "99999.5 रुपये" in weekly_message([e("sale", "x", 99999.5)], WED)
