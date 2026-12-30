
from datetime import date
from decimal import Decimal

from packages.db.ledger.summaries import (
    calculate_weekly_summary,
    generate_weekly_report,
)

BUSINESS_ID = "06618f9c-7ddc-4b46-9865-409e70e967d9"
FOUNDER_ID = "ef7a9c2b-7045-448f-93c8-3a23616bf4fe"


def test_live_weekly_summary():
    summary = calculate_weekly_summary(
        business_id=BUSINESS_ID,
        founder_id=FOUNDER_ID,
        reference_date=date(2026, 12, 22),
    )

    print("\nLive weekly summary:")
    print(summary)

    assert summary["total_sales"] == Decimal("5000.00")
    assert summary["total_expenses"] == Decimal("2000.00")
    assert summary["net_profit"] == Decimal("3000.00")


def test_live_weekly_report_generation():
    result = generate_weekly_report(
        business_id=BUSINESS_ID,
        founder_id=FOUNDER_ID,
        reference_date=date(2026, 12, 22),
    )

    summary = result["summary"]
    saved_report = result["saved_report"]

    print("\nSaved weekly report:")
    print(saved_report)

    assert summary["total_sales"] == Decimal("5000.00")
    assert summary["total_expenses"] == Decimal("2000.00")
    assert summary["net_profit"] == Decimal("3000.00")

    assert saved_report is not None
