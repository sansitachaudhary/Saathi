from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .loan_application import format_currency


def _build(title, subtitle, sections):

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        title=title,
        author="Saathi",
        leftMargin=48,
        rightMargin=48,
        topMargin=52,
        bottomMargin=52,
    )

    styles = getSampleStyleSheet()

    navy = colors.HexColor("#123A36")

    styles["Heading1"].textColor = navy
    styles["Heading2"].textColor = navy
    styles["BodyText"].leading = 15

    story = [
        Paragraph("SAATHI", styles["Heading2"]),
        Paragraph(escape(title), styles["Heading1"]),
        Paragraph(escape(subtitle), styles["BodyText"]),
        Spacer(1, 16),
    ]

    for heading, items in sections:

        if heading:
            story.append(
                Paragraph(escape(heading), styles["Heading2"])
            )

        for item in items:
            if isinstance(item, str):
                story.append(
                    Paragraph(escape(item), styles["BodyText"])
                )
            else:
                story.append(item)

    doc.build(story)

    return buffer.getvalue()


def weekly_pdf(summary, demo=False):

    table = Table(
        [
            ["Sales", format_currency(summary["total_sales"])],
            ["Expenses", format_currency(summary["total_expenses"])],
            ["Net profit", format_currency(summary["net_profit"])],
        ],
        colWidths=[265, 205],
        hAlign="LEFT",
    )

    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -2),
                 colors.HexColor("#EDF5F2")),

                ("BACKGROUND", (0, -1), (-1, -1),
                 colors.HexColor("#123A36")),

                ("TEXTCOLOR", (0, -1), (-1, -1), colors.white),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
            ]
        )
    )

    period = (
        f"{summary['week_start_date']:%d %b %Y} "
        f"to {summary['week_end_date']:%d %b %Y}"
    )

    return _build(
        "Demo weekly ledger" if demo else "Weekly ledger",
        period,
        [
            (
                "",
                [
                    table,
                    Spacer(1, 10),
                    "Only confirmed entries are included. "
                    "Pending and rejected amounts are excluded.",
                ],
            )
        ],
    )


def checklist_pdf(scheme):

    reviewer = (
        scheme.source.verified_by or ""
    ).strip().lower()

    if (
        scheme.status != "verified"
        or not reviewer
        or reviewer.startswith(("your_", "todo", "tbd"))
        or not scheme.source.url.startswith("https://")
    ):
        raise ValueError("Scheme review incomplete")

    return _build(
        scheme.name,
        "Document checklist and application steps",
        [
            (
                "Documents",
                scheme.documents_required
                or ["Check the official source."],
            ),
            (
                "Steps",
                [
                    f"{n}. {step}"
                    for n, step in enumerate(scheme.steps, 1)
                ]
                or ["Check the official source."],
            ),
            (
                "Official source",
                [
                    scheme.source.url,
                    f"Last reviewed {scheme.last_reviewed}",
                    "Check current requirements on the official portal.",
                    "Approval is not guaranteed.",
                    "Never share passwords or OTPs in chat.",
                ],
            ),
        ],
    )