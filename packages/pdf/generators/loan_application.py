
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)


def format_currency(value):
    """Format a number as Indian Rupees."""
    amount = Decimal(str(value or 0))
    return f"Rs. {amount:,.2f}"


def generate_loan_application(
    founder,
    business,
    financial_summary,
    transactions=None,
    output_path=None,
):
    """
    Generate a PDF loan application summary.

    Parameters:
        founder: Founder profile dictionary.
        business: Business information dictionary.
        financial_summary: Weekly/monthly financial summary dictionary.
        transactions: Optional list of transaction dictionaries.
        output_path: Optional path to save the PDF.

    Returns:
        PDF bytes when output_path is not provided.
        Otherwise, returns the saved file path.
    """

    transactions = transactions or []

    buffer = BytesIO()

    destination = output_path if output_path else buffer

    document = SimpleDocTemplate(
        destination,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontSize=20,
            leading=25,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#17365D"),
            spaceAfter=8,
        )
    )

    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading2"],
            fontSize=12,
            textColor=colors.HexColor("#17365D"),
            spaceBefore=12,
            spaceAfter=7,
        )
    )

    styles.add(
        ParagraphStyle(
            name="SmallText",
            parent=styles["Normal"],
            fontSize=8,
            leading=11,
        )
    )

    story = []

    # Header
    story.append(Paragraph("SAATHI", styles["ReportTitle"]))
    story.append(
        Paragraph(
            "Small Business Loan Application Summary",
            styles["Heading2"],
        )
    )
    story.append(Spacer(1, 8))

    story.append(
        Paragraph(
            f"Generated on: {date.today().strftime('%d %B %Y')}",
            styles["Normal"],
        )
    )

    # Founder information
    story.append(
        Paragraph("1. Applicant Information", styles["SectionHeading"])
    )

    founder_data = [
        ["Full Name", founder.get("full_name", "Not provided")],
        ["Phone Number", founder.get("phone_number", "Not provided")],
        ["Location", founder.get("location", "Not provided")],
        ["Preferred Language", founder.get("preferred_language", "English")],
    ]

    founder_table = Table(
        founder_data,
        colWidths=[55 * mm, 110 * mm],
    )

    # Business information
    story.append(founder_table)

    story.append(
        Paragraph("2. Business Information", styles["SectionHeading"])
    )

    business_data = [
        ["Business Name", business.get("business_name", "Not provided")],
        ["Business Type", business.get("business_type", "Not provided")],
        [
            "Starting Capital",
            format_currency(business.get("starting_capital")),
        ],
    ]

    business_table = Table(
        business_data,
        colWidths=[55 * mm, 110 * mm],
    )

    # Financial summary
    story.append(business_table)

    story.append(
        Paragraph("3. Financial Summary", styles["SectionHeading"])
    )

    sales = financial_summary.get("total_sales", 0)
    expenses = financial_summary.get("total_expenses", 0)
    profit = financial_summary.get("net_profit", 0)

    financial_data = [
        ["Financial Metric", "Amount"],
        ["Total Sales", format_currency(sales)],
        ["Total Expenses", format_currency(expenses)],
        ["Net Profit", format_currency(profit)],
    ]

    financial_table = Table(
        financial_data,
        colWidths=[82 * mm, 83 * mm],
    )

    # Transaction history
    story.append(
        Paragraph("4. Transaction History", styles["SectionHeading"])
    )

    transaction_data = [
        ["Date", "Type", "Description", "Amount"]
    ]

    for transaction in transactions:
        transaction_data.append(
            [
                str(transaction.get("transaction_date", "")),
                str(transaction.get("transaction_type", "")),
                str(transaction.get("description") or ""),
                format_currency(transaction.get("amount", 0)),
            ]
        )

    if not transactions:
        transaction_data.append(
            ["-", "-", "No transactions available", "-"]
        )

    transaction_table = Table(
        transaction_data,
        colWidths=[27 * mm, 25 * mm, 75 * mm, 38 * mm],
        repeatRows=1,
    )

    # Common table styling
    common_style = TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ])

    founder_table.setStyle(common_style)
    business_table.setStyle(common_style)

    financial_table.setStyle(
        TableStyle(
            common_style.getCommands() + [
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#17365D")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ]
        )
    )

    transaction_table.setStyle(
        TableStyle(
            common_style.getCommands() + [
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#17365D")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ]
        )
    )

    story.append(financial_table)
    story.append(transaction_table)

    # Disclaimer
    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            "<b>Declaration:</b> This document is a summary of "
            "business information and financial records provided "
            "by the applicant. It is not a loan approval or a "
            "guarantee of financial performance. All information "
            "should be verified before submission.",
            styles["SmallText"],
        )
    )

    document.build(story)

    if output_path:
        return str(output_path)

    return buffer.getvalue()
