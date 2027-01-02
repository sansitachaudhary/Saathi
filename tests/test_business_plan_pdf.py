from types import SimpleNamespace

import pytest

from packages.pdf.generators.business_plan import (
    _font_markup,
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


def test_font_never_changes_inside_a_word():
    # Like the server's fonts: only the Latin one has English letters.

    def font(name, characters):
        return SimpleNamespace(
            fontName=name,
            face=SimpleNamespace(charToGlyph={ord(c) for c in characters}),
        )

    hindi = font("H", '"-लिखिए')
    latin = font("L", '"-fsaiGST')

    assert _font_markup('"fssai" लिखिए', hindi, latin) == (
        '<font name="L">"fssai"</font> <font name="H">लिखिए</font>'
    )
    assert _font_markup("GST-लिखिए", hindi, latin) == (
        '<font name="L">GST-</font> <font name="H">लिखिए</font>'
    )
