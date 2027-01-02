import asyncio
import re
from decimal import Decimal
import logging

from packages.pdf.generators.business_plan import (
    business_plan_pdf,
)

from app.services import demo_ledger
from app.services.scheme_assessment import get_verified_scheme
from app.services.scheme_navigator import detect_scheme_ids
from app.whatsapp.client import send_document, send_text, is_capturing

from packages.db.connection import get_connection
from packages.db.ledger.summaries import get_week_dates
from packages.pdf.generators.chat import weekly_pdf, checklist_pdf


def _report(phone):

    start, end = get_week_dates()

    demo = phone.startswith(demo_ledger.PREFIX)

    if demo:

        entries = [
            row
            for row in demo_ledger.read(phone, "confirmed")
            if start <= row[6] <= end
        ]

        sales = sum(
            (row[3] for row in entries if row[2] == "income"),
            Decimal(0),
        )

        expenses = sum(
            (row[3] for row in entries if row[2] == "expense"),
            Decimal(0),
        )

    else:

        if not re.fullmatch(r"[0-9]{8,15}", phone):
            return "Please use a registered WhatsApp number."

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    COALESCE(SUM(t.amount) FILTER (
                        WHERE t.transaction_type = 'income'
                    ), 0),
                    COALESCE(SUM(t.amount) FILTER (
                        WHERE t.transaction_type = 'expense'
                    ), 0)
                FROM public.founders f
                JOIN public.businesses b
                    ON b.founder_id = f.id
                LEFT JOIN public.transactions t
                    ON t.business_id = b.id
                    AND t.confirmation_status = 'confirmed'
                    AND t.transaction_date BETWEEN %s AND %s
                WHERE f.phone_number = %s
                GROUP BY b.id
                LIMIT 2
                """,
                (start, end, phone),
            ).fetchall()

        if len(rows) != 1:
            return "A single registered business is required."

        sales, expenses = rows[0]

    summary = {
        "week_start_date": start,
        "week_end_date": end,
        "total_sales": sales,
        "total_expenses": expenses,
        "net_profit": sales - expenses,
    }

    return "saathi-weekly.pdf", weekly_pdf(summary, demo=demo)


def _make_document(phone, command):

    if command in {
        "weekly pdf",
        "weekly report pdf",
        "khata pdf",
        "हिसाब pdf",
        "साप्ताहिक रिपोर्ट pdf",
    }:
        return _report(phone)

    scheme_ids = detect_scheme_ids(command)

    if len(scheme_ids) == 1:

        scheme = get_verified_scheme(scheme_ids[0])

        if scheme:
            try:
                return (
                    f"saathi-{scheme_ids[0]}.pdf",
                    checklist_pdf(scheme),
                )
            except ValueError:
                pass

        return "The scheme checklist is awaiting verification."

    return "Try weekly pdf or a verified scheme name followed by pdf."


async def handle_pdf(phone, text):

    command = " ".join(
        text.casefold().strip(" .!?।").split()
    )

    if not re.search(r"(?<!\w)pdf(?!\w)", command):
        return False

    demo = phone.startswith(demo_ledger.PREFIX)

    if demo != is_capturing():
        return True

    result = await asyncio.to_thread(_make_document, phone, command)

    if isinstance(result, str):
        await send_text(phone, result)
    else:
        filename, content = result
        await send_document(phone, filename, content)

    return True


async def send_business_plan_pdf(phone: str, plan: str) -> bool:
    """Deliver the existing business plan to its originating chat."""

    demo = phone.startswith(demo_ledger.PREFIX)

    if demo != is_capturing():
        return False

    try:

        content = await asyncio.to_thread(
            business_plan_pdf,
            plan,
        )

        await send_document(
            phone,
            "saathi-business-plan.pdf",
            content,
        )

        return True

    except Exception as exc:

        logging.getLogger(__name__).warning(
            "Business plan PDF delivery failed: %s",
            type(exc).__name__,
        )

        return False