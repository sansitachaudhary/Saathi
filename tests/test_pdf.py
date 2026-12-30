
from io import BytesIO

from packages.pdf.generators.loan_application import (
    generate_loan_application,
    format_currency,
)


def test_format_currency():
    assert format_currency(1500) == "Rs. 1,500.00"


def test_generate_loan_application():
    founder = {
        "full_name": "Test Founder",
        "phone_number": "9999999999",
        "location": "Delhi",
        "preferred_language": "Hindi",
    }

    business = {
        "business_name": "Test Business",
        "business_type": "Food",
        "starting_capital": 50000,
    }

    financial_summary = {
        "total_sales": 25000,
        "total_expenses": 10000,
        "net_profit": 15000,
    }

    pdf_bytes = generate_loan_application(
        founder=founder,
        business=business,
        financial_summary=financial_summary,
        transactions=[],
    )

    assert isinstance(pdf_bytes, bytes)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000
