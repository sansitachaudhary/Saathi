"""Mentor side of handoffs: who may log in, who gets each request, and its status.

The API connects as the database owner, which bypasses row-level security, so every
query here that serves a mentor must filter on mentor_id itself.
"""
from typing import Optional
from uuid import UUID

from app.services.mentor_handoff import get_connection

# new status -> the status a request must have now
ALLOWED_FROM = {"accepted": "pending", "declined": "pending", "done": "accepted"}

# Any fixed number: makes simultaneous assignments wait for each other.
_ASSIGN_LOCK = 730_041

_COLUMNS = """id, founder_first_name, business, location, need, ledger_highlights,
              ledger_consent, status, created_at"""


def _record(row) -> dict:
    """What a mentor may see. No founder id and no phone number."""
    return {
        "id": str(row[0]),
        "founderFirstName": row[1],
        "business": row[2],
        "location": row[3],
        "need": row[4],
        "ledgerHighlights": list(row[5]) if row[6] else [],
        "consentGiven": True,  # the table refuses rows without it
        "ledgerConsent": row[6],
        "status": row[7],
        "createdAt": row[8].isoformat(),
    }


def get_mentor_name(user_id: UUID) -> Optional[str]:
    """The name of an approved, active mentor, or None."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT full_name FROM public.mentors WHERE user_id = %s AND active", (user_id,))
        row = cur.fetchone()
    return row[0] if row else None


def assign_waiting() -> None:
    """Give each pending request without an active mentor to the one with the least open work.
    A mentor who declined this founder before is chosen last."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(%s)", (_ASSIGN_LOCK,))
        cur.execute(
            """
            SELECT h.id, h.founder_id
            FROM public.mentor_handoffs AS h
            LEFT JOIN public.mentors AS m ON m.user_id = h.mentor_id AND m.active
            WHERE h.status = 'pending' AND m.user_id IS NULL
            ORDER BY h.created_at
            """
        )
        for handoff_id, founder_id in cur.fetchall():
            cur.execute(
                """
                UPDATE public.mentor_handoffs
                SET updated_at = NOW(), mentor_id = (
                    SELECT m.user_id
                    FROM public.mentors AS m
                    LEFT JOIN public.mentor_handoffs AS o ON o.mentor_id = m.user_id
                    WHERE m.active AND m.user_id <> %(founder)s
                    GROUP BY m.user_id, m.created_at
                    ORDER BY
                        COUNT(*) FILTER (
                            WHERE o.status = 'declined' AND o.founder_id = %(founder)s
                        ) > 0,
                        COUNT(*) FILTER (WHERE o.status IN ('pending', 'accepted')),
                        m.created_at
                    LIMIT 1
                )
                WHERE id = %(handoff)s AND status = 'pending'
                """,
                {"founder": founder_id, "handoff": handoff_id},
            )


def list_handoffs(mentor_id: UUID) -> list[dict]:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT {_COLUMNS} FROM public.mentor_handoffs
            WHERE mentor_id = %s AND status <> 'withdrawn'
            ORDER BY created_at DESC
            """,
            (mentor_id,),
        )
        return [_record(row) for row in cur.fetchall()]


def get_handoff(handoff_id: UUID, mentor_id: UUID) -> Optional[dict]:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT {_COLUMNS} FROM public.mentor_handoffs
            WHERE id = %s AND mentor_id = %s AND status <> 'withdrawn'
            """,
            (handoff_id, mentor_id),
        )
        row = cur.fetchone()
    return _record(row) if row else None


def update_status(handoff_id: UUID, mentor_id: UUID, status: str) -> Optional[tuple[dict, str]]:
    """(the updated request, the founder's phone), or None if it can't make this change."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            UPDATE public.mentor_handoffs
            SET status = %s, updated_at = NOW()
            WHERE id = %s AND mentor_id = %s AND status = %s
            RETURNING {_COLUMNS},
                (SELECT phone_number FROM public.founders WHERE founders.id = founder_id)
            """,
            (status, handoff_id, mentor_id, ALLOWED_FROM[status]),
        )
        row = cur.fetchone()
    return (_record(row), row[9] or "") if row else None
