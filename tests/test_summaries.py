
from datetime import date
from decimal import Decimal

from packages.db.ledger.summaries import get_week_dates


def test_week_dates_for_monday():
    start, end = get_week_dates(date(2026, 12, 21))

    assert start == date(2026, 12, 21)
    assert end == date(2026, 12, 27)


def test_week_dates_for_sunday():
    start, end = get_week_dates(date(2026, 12, 27))

    assert start == date(2026, 12, 21)
    assert end == date(2026, 12, 27)


def test_week_dates_for_string():
    start, end = get_week_dates("2026-12-22")

    assert start == date(2026, 12, 21)
    assert end == date(2026, 12, 27)
