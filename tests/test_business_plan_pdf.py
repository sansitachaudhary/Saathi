import pytest

from packages.pdf.generators.business_plan import (
    business_plan_pdf,
)


def test_english_business_plan_pdf():

    content = business_plan_pdf(
        "*Business Plan*\n"
        "Week 1: Research local suppliers."
    )

    assert content.startswith(b"%PDF")
    assert len(content) > 1000


def test_hindi_business_plan_pdf():

    content = business_plan_pdf(
        "*आपका बिजनेस प्लान*\n"
        "हफ्ता 1: बाजार की जानकारी लें।\n"
        "• सामान की सूची बनाएं।\n"
        "• GST और Udyam की जानकारी लें।"
    )

    assert content.startswith(b"%PDF")
    assert b"/FontFile2" in content


def test_empty_business_plan_rejected():

    with pytest.raises(ValueError):
        business_plan_pdf("  ")


def test_special_characters():

    content = business_plan_pdf(
        "Purchase notebooks & pens.\n"
        "Compare prices < 100."
    )

    assert content.startswith(b"%PDF")