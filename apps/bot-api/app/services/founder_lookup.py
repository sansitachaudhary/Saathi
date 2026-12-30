
"""Founder profile lookup for mentor handoffs."""

from dataclasses import dataclass
from uuid import UUID
from typing import Optional

@dataclass(frozen=True)
class FounderDetails:
    founder_id: UUID
    first_name: str
    business_id: UUID
    business_name: str
    location: str


def get_connection():
    from packages.db.connection import (
        get_connection as connect,
    )

    return connect()


def normalize_phone(phone: str) -> str:
    """Normalize a WhatsApp phone identifier."""

    phone = phone.strip()

    if phone.startswith("+"):
        phone = phone[1:]

    if not phone.isascii() or not phone.isdigit():
        raise ValueError("Invalid phone identifier.")

    if not 8 <= len(phone) <= 15:
        raise ValueError("Invalid phone length.")

    return phone


def lookup_founder(
    wa_id: str,
) -> Optional[FounderDetails]:
    """
    Look up a founder using a trusted WhatsApp sender ID.

    Caller must verify the sender and account binding
    before using this function for real data access.
    """

    phone = normalize_phone(wa_id)

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(
                """
                SELECT
                    f.id,
                    f.full_name,
                    b.id,
                    b.business_name,
                    f.location

                FROM public.founders AS f

                JOIN public.businesses AS b
                    ON b.founder_id = f.id

                WHERE f.phone_number IN (%s, %s)

                LIMIT 2
                """,
                (phone, "+" + phone),
            )

            rows = cur.fetchall()

    # Avoid guessing when multiple businesses
    # or matching profiles exist.
    if len(rows) != 1:
        return None

    row = rows[0]

    full_name = (row[1] or "").strip()
    business_name = (row[3] or "").strip()
    location = (row[4] or "").strip()

    if not full_name or not business_name or not location:
        return None

    return FounderDetails(
        founder_id=UUID(str(row[0])),
        first_name=full_name.split()[0],
        business_id=UUID(str(row[2])),
        business_name=business_name,
        location=location,
    )
