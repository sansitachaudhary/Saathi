from datetime import date

from packages.pdf.generators.chat import weekly_pdf


def sample_summary():
    return {
        "week_start_date": date(2026, 12, 28),
        "week_end_date": date(2027, 1, 3),
        "total_sales": 20350,
        "total_expenses": 5050,
        "net_profit": 15300,
    }


def test_weekly_pdf():
    result = weekly_pdf(sample_summary())

    assert isinstance(result, bytes)
    assert result.startswith(b"%PDF")
    assert len(result) > 1000


def test_demo_weekly_pdf():
    result = weekly_pdf(
        sample_summary(),
        demo=True,
    )

    assert result.startswith(b"%PDF")
    assert len(result) > 1000