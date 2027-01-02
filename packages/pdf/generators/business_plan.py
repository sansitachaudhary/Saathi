"""Generate business plan PDFs from existing AI-generated plans."""

import os
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import RLock
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)


_LOCK = RLock()


@lru_cache(maxsize=1)
def _load_fonts():

    import uharfbuzz

    windows_font = (
        Path(os.environ.get("WINDIR", "C:/Windows"))
        / "Fonts"
        / "Nirmala.ttc"
    )

    linux_font = Path(
        "/usr/share/fonts/truetype/noto/"
        "NotoSansDevanagari-Regular.ttf"
    )

    linux_latin = Path(
        "/usr/share/fonts/truetype/noto/"
        "NotoSans-Regular.ttf"
    )

    if windows_font.is_file():
        hindi_path = windows_font
        latin_path = windows_font

    elif linux_font.is_file() and linux_latin.is_file():
        hindi_path = linux_font
        latin_path = linux_latin

    else:
        raise RuntimeError(
            "A supported Hindi PDF font is not installed."
        )

    hindi = TTFont(
        "SaathiHindi",
        str(hindi_path),
        shapable=True,
    )

    latin = TTFont(
        "SaathiLatin",
        str(latin_path),
        shapable=True,
    )

    pdfmetrics.registerFont(hindi)
    pdfmetrics.registerFont(latin)

    return hindi, latin


def _word_runs(word, fonts):
    """Split a word into (font, text) runs, in one font whenever a font has every letter."""

    def has(font, text):
        return all(ord(ch) in font.face.charToGlyph for ch in text)

    for font in fonts:
        if has(font, word):
            return [(font.fontName, word)]

    runs = []
    current = None

    for ch in word:

        if current is None or not has(current, ch):

            current = next((f for f in fonts if has(f, ch)), None)

            if current is None:
                raise ValueError(
                    "The plan contains an unsupported character."
                )

            runs.append((current.fontName, ""))

        runs[-1] = (runs[-1][0], runs[-1][1] + ch)

    return runs


def _font_markup(text, hindi, latin):
    """Choose fonts word by word.

    ReportLab draws the wrong letters when the font changes inside a word,
    so a word that needs both fonts is split with a space.
    """

    return " ".join(
        f'<font name="{font}">{escape(run)}</font>'
        for word in text.split()
        for font, run in _word_runs(word, (latin, hindi))
    )


def business_plan_pdf(plan: str) -> bytes:
    """Render the original plan without inventing financial figures."""

    if not isinstance(plan, str) or not plan.strip():
        raise ValueError("Business plan cannot be empty.")

    if len(plan) > 30000:
        raise ValueError("Business plan is too long.")

    with _LOCK:

        buffer = BytesIO()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            title="Saathi Business Plan",
            author="Saathi",
            leftMargin=48,
            rightMargin=48,
            topMargin=48,
            bottomMargin=48,
        )

        try:
            plan.encode("cp1252")
            unicode_required = False

        except UnicodeEncodeError:
            unicode_required = True

        hindi = latin = None

        if unicode_required:

            hindi, latin = _load_fonts()
            body_font = hindi.fontName

        else:

            body_font = "Helvetica"

        title_style = ParagraphStyle(
            "PlanTitle",
            fontName="Helvetica-Bold",
            fontSize=23,
            leading=30,
            textColor=colors.HexColor("#123A36"),
            spaceAfter=14,
        )

        heading_style = ParagraphStyle(
            "PlanHeading",
            fontName=body_font,
            shaping=int(unicode_required),
            fontSize=14,
            leading=22,
            textColor=colors.HexColor("#146044"),
            spaceBefore=8,
            spaceAfter=6,
            keepWithNext=True,
        )

        body_style = ParagraphStyle(
            "PlanBody",
            fontName=body_font,
            shaping=int(unicode_required),
            fontSize=11,
            leading=19,
            spaceAfter=5,
        )

        story = [
            Paragraph("SAATHI", title_style),
            Paragraph("Business Plan", title_style),
            Spacer(1, 8),
        ]

        for raw_line in plan.splitlines():

            line = raw_line.strip().expandtabs(4)

            if not line:
                story.append(Spacer(1, 8))
                continue

            is_heading = (
                line.startswith("*")
                and line.endswith("*")
                and len(line) > 2
            )

            if is_heading:
                line = line[1:-1]

            markup = (
                _font_markup(line, hindi, latin)
                if unicode_required
                else escape(line)
            )

            story.append(
                Paragraph(
                    markup,
                    heading_style
                    if is_heading
                    else body_style,
                )
            )

        story.extend([
            Spacer(1, 16),
            Paragraph(
                "Planning guidance only. Verify actual expenses "
                "and requirements before starting.",
                ParagraphStyle(
                    "Disclaimer",
                    fontName="Helvetica",
                    fontSize=9,
                    leading=14,
                    textColor=colors.gray,
                ),
            ),
        ])

        doc.build(story)

        return buffer.getvalue()