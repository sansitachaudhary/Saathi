
from packages.db.connection import get_connection


def get_founder_by_phone(phone_number):
    """Find a founder using their WhatsApp phone number."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, full_name, phone_number
                FROM public.founders
                WHERE phone_number = %s
                """,
                (phone_number,)
            )
            return cur.fetchone()


def get_founder_businesses(founder_id):
    """Return all businesses belonging to a founder."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, business_name, business_type
                FROM public.businesses
                WHERE founder_id = %s
                ORDER BY created_at ASC
                """,
                (founder_id,)
            )
            return cur.fetchall()
