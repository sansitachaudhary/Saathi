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
                (phone_number,),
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
                (founder_id,),
            )
            return cur.fetchall()


def get_default_business(phone_number):
    """Retrieve the founder and businesses in one query."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    f.id,
                    f.full_name,
                    f.phone_number,
                    b.id,
                    b.business_name,
                    b.business_type
                FROM public.founders f
                LEFT JOIN public.businesses b
                    ON b.founder_id = f.id
                WHERE f.phone_number = %s
                ORDER BY b.created_at ASC
                """,
                (phone_number,),
            )

            rows = cur.fetchall()

    if not rows:
        return {
            "status": "not_found",
            "founder": None,
            "business": None,
        }

    founder = tuple(rows[0][:3])

    businesses = [
        tuple(row[3:6])
        for row in rows
        if row[3] is not None
    ]

    if not businesses:
        return {
            "status": "no_business",
            "founder": founder,
            "business": None,
        }

    if len(businesses) > 1:
        return {
            "status": "selection_required",
            "founder": founder,
            "businesses": businesses,
        }

    return {
        "status": "selected",
        "founder": founder,
        "business": businesses[0],
    }