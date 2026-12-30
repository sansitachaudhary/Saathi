
from packages.db.connection import get_connection
from packages.db.ledger.validators import validate_transaction


def _verify_business_ownership(cur, business_id, founder_id):
    """Check whether a business belongs to the founder."""

    cur.execute(
        """
        SELECT id
        FROM public.businesses
        WHERE id = %s AND founder_id = %s
        """,
        (business_id, founder_id)
    )

    if cur.fetchone() is None:
        raise ValueError("Business not found or access denied.")


def add_transaction(business_id, founder_id, data):
    """Add a new income or expense transaction."""

    validated = validate_transaction(data)

    with get_connection() as conn:
        with conn.cursor() as cur:
            _verify_business_ownership(
                cur, business_id, founder_id
            )

            cur.execute(
                """
                INSERT INTO public.transactions (
                    business_id,
                    transaction_type,
                    amount,
                    quantity,
                    description,
                    transaction_date
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id, business_id, transaction_type,
                          amount, quantity, description,
                          transaction_date, confirmation_status
                """,
                (
                    business_id,
                    validated["transaction_type"],
                    validated["amount"],
                    validated["quantity"],
                    validated["description"],
                    validated["transaction_date"]
                )
            )

            return cur.fetchone()


def get_transactions(business_id, founder_id):
    """Get all transactions belonging to a business."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            _verify_business_ownership(
                cur, business_id, founder_id
            )

            cur.execute(
                """
                SELECT *
                FROM public.transactions
                WHERE business_id = %s
                ORDER BY transaction_date DESC, created_at DESC
                """,
                (business_id,)
            )

            return cur.fetchall()


def get_transaction(transaction_id, business_id, founder_id):
    """Get one transaction belonging to the founder's business."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            _verify_business_ownership(
                cur, business_id, founder_id
            )

            cur.execute(
                """
                SELECT *
                FROM public.transactions
                WHERE id = %s AND business_id = %s
                """,
                (transaction_id, business_id)
            )

            return cur.fetchone()


def update_transaction(
    transaction_id,
    business_id,
    founder_id,
    data
):
    """Update an existing transaction."""

    validated = validate_transaction(data)

    with get_connection() as conn:
        with conn.cursor() as cur:
            _verify_business_ownership(
                cur, business_id, founder_id
            )

            cur.execute(
                """
                UPDATE public.transactions
                SET
                    transaction_type = %s,
                    amount = %s,
                    quantity = %s,
                    description = %s,
                    transaction_date = %s,
                    updated_at = NOW()
                WHERE id = %s AND business_id = %s
                RETURNING *
                """,
                (
                    validated["transaction_type"],
                    validated["amount"],
                    validated["quantity"],
                    validated["description"],
                    validated["transaction_date"],
                    transaction_id,
                    business_id
                )
            )

            result = cur.fetchone()

            if result is None:
                raise ValueError("Transaction not found.")

            return result


def delete_transaction(transaction_id, business_id, founder_id):
    """Delete a transaction belonging to a business."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            _verify_business_ownership(
                cur, business_id, founder_id
            )

            cur.execute(
                """
                DELETE FROM public.transactions
                WHERE id = %s AND business_id = %s
                RETURNING id
                """,
                (transaction_id, business_id)
            )

            result = cur.fetchone()

            if result is None:
                raise ValueError("Transaction not found.")

            return result[0]


def confirm_transaction(transaction_id, business_id, founder_id):
    """Confirm a pending transaction belonging to the founder."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            _verify_business_ownership(
                cur, business_id, founder_id
            )

            cur.execute(
                """
                UPDATE public.transactions
                SET
                    confirmation_status = 'confirmed',
                    updated_at = NOW()
                WHERE id = %s
                AND business_id = %s
                AND confirmation_status = 'pending'
                RETURNING *
                """,
                (transaction_id, business_id)
            )

            result = cur.fetchone()

            if result is None:
                raise ValueError(
                    "Pending transaction not found or already processed."
                )

            return result


def reject_transaction(transaction_id, business_id, founder_id):
    """Reject a pending transaction belonging to the founder."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            _verify_business_ownership(
                cur, business_id, founder_id
            )

            cur.execute(
                """
                UPDATE public.transactions
                SET
                    confirmation_status = 'rejected',
                    updated_at = NOW()
                WHERE id = %s
                AND business_id = %s
                AND confirmation_status = 'pending'
                RETURNING *
                """,
                (transaction_id, business_id)
            )

            result = cur.fetchone()

            if result is None:
                raise ValueError(
                    "Pending transaction not found or already processed."
                )

            return result


def get_pending_transactions(business_id, founder_id):
    """Retrieve pending transactions for a founder's business."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            _verify_business_ownership(
                cur, business_id, founder_id
            )

            cur.execute(
                """
                SELECT
                    id,
                    business_id,
                    transaction_type,
                    amount,
                    quantity,
                    description,
                    transaction_date,
                    confirmation_status
                FROM public.transactions
                WHERE business_id = %s
                AND confirmation_status = 'pending'
                ORDER BY created_at ASC
                """,
                (business_id,)
            )

            return cur.fetchall()
