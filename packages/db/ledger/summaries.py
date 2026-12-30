
from datetime import date, timedelta
from decimal import Decimal

from packages.db.connection import get_connection
from packages.db.ledger.transactions import _verify_business_ownership


def get_week_dates(reference_date=None):
    """
    Return Monday and Sunday for the week containing reference_date.
    """

    if reference_date is None:
        reference_date = date.today()

    if isinstance(reference_date, str):
        reference_date = date.fromisoformat(reference_date)

    week_start = reference_date - timedelta(days=reference_date.weekday())
    week_end = week_start + timedelta(days=6)

    return week_start, week_end


def calculate_weekly_summary(
    business_id,
    founder_id,
    reference_date=None
):
    """
    Calculate weekly sales, expenses and net profit.
    Only confirmed transactions are included.
    """

    week_start, week_end = get_week_dates(reference_date)

    with get_connection() as conn:
        with conn.cursor() as cur:

            _verify_business_ownership(
                cur, business_id, founder_id
            )

            cur.execute(
                """
                SELECT
                    COALESCE(
                        SUM(amount) FILTER (
                            WHERE transaction_type = 'income'
                        ), 0
                    ) AS total_sales,

                    COALESCE(
                        SUM(amount) FILTER (
                            WHERE transaction_type = 'expense'
                        ), 0
                    ) AS total_expenses

                FROM public.transactions

                WHERE business_id = %s
                AND transaction_date BETWEEN %s AND %s
                AND confirmation_status = 'confirmed'
                """,
                (business_id, week_start, week_end)
            )

            result = cur.fetchone()

            total_sales = Decimal(str(result[0]))
            total_expenses = Decimal(str(result[1]))

            net_profit = total_sales - total_expenses

            return {
                "business_id": business_id,
                "week_start_date": week_start,
                "week_end_date": week_end,
                "total_sales": total_sales,
                "total_expenses": total_expenses,
                "net_profit": net_profit
            }



def save_weekly_summary(summary, founder_id):
    """
    Save or update a weekly report after verifying business ownership.
    """

    with get_connection() as conn:
        with conn.cursor() as cur:

            _verify_business_ownership(
                cur,
                summary["business_id"],
                founder_id
            )

            cur.execute(
                """
                INSERT INTO public.weekly_reports (
                    business_id,
                    week_start_date,
                    total_sales,
                    total_expenses,
                    net_profit,
                    generated_at
                )
                VALUES (%s, %s, %s, %s, %s, NOW())

                ON CONFLICT (business_id, week_start_date)

                DO UPDATE SET
                    total_sales = EXCLUDED.total_sales,
                    total_expenses = EXCLUDED.total_expenses,
                    net_profit = EXCLUDED.net_profit,
                    generated_at = NOW()

                RETURNING *
                """,
                (
                    summary["business_id"],
                    summary["week_start_date"],
                    summary["total_sales"],
                    summary["total_expenses"],
                    summary["net_profit"]
                )
            )

            return cur.fetchone()



def generate_weekly_report(
    business_id,
    founder_id,
    reference_date=None
):
    """
    Calculate and save a weekly business report.
    """

    summary = calculate_weekly_summary(
        business_id=business_id,
        founder_id=founder_id,
        reference_date=reference_date
    )

    saved_report = save_weekly_summary(
    summary=summary,
    founder_id=founder_id
)

    return {
        "summary": summary,
        "saved_report": saved_report
    }
