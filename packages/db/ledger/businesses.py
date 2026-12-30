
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


def get_default_business(phone_number):
    """
    Find the founder and select their business automatically
    when they have exactly one registered business.

    Returns:
        {
            "status": "selected",
            "founder": founder,
            "business": business
        }

        or a status of "not_found", "no_business",
        or "selection_required".
    """

    founder = get_founder_by_phone(phone_number)

    if founder is None:
        return {
            "status": "not_found",
            "founder": None,
            "business": None
        }

    founder_id = founder[0]
    businesses = get_founder_businesses(founder_id)

    if len(businesses) == 0:
        return {
            "status": "no_business",
            "founder": founder,
            "business": None
        }

    if len(businesses) > 1:
        return {
            "status": "selection_required",
            "founder": founder,
            "businesses": businesses
        }

    return {
        "status": "selected",
        "founder": founder,
        "business": businesses[0]
    }
