"""Check approved-mentor access. Test rows are always rolled back."""
import psycopg

from packages.db.config import settings
from packages.db.member3 import CheckError, audit, require


def visible(conn, uid, handoff_id):
    with conn.transaction(force_rollback=True):
        conn.execute("SET LOCAL ROLE authenticated")
        conn.execute(
            "SELECT set_config('request.jwt.claim.sub', %s, true), "
            "set_config('request.jwt.claims', "
            "json_build_object('sub', %s::text, 'role', 'authenticated')::text, true)",
            (str(uid), str(uid)),
        )
        return conn.execute(
            "SELECT COUNT(*) FROM public.mentor_handoffs WHERE id = %s",
            (handoff_id,),
        ).fetchone()[0]


def check(conn):
    founder = conn.execute(
        "SELECT id FROM public.founders ORDER BY created_at LIMIT 1"
    ).fetchone()
    require(founder, "Need one registered founder.")

    other = conn.execute(
        "SELECT id FROM auth.users WHERE id <> %s LIMIT 1", founder
    ).fetchone()
    require(other, "Need a second Auth user.")
    mentor = other[0]

    conn.execute("DELETE FROM public.mentors WHERE user_id = %s", (mentor,))
    handoff = conn.execute(
        """
        INSERT INTO public.mentor_handoffs (
            founder_id, founder_first_name, business, location,
            need, consent_given, mentor_id
        )
        VALUES (%s, 'Test', 'Test', 'Test', 'Test', TRUE, %s)
        RETURNING id
        """,
        (founder[0], mentor),
    ).fetchone()[0]

    require(visible(conn, mentor, handoff) == 0, "Unapproved user has access.")

    conn.execute(
        "INSERT INTO public.mentors (user_id, full_name) VALUES (%s, 'Test')",
        (mentor,),
    )
    require(visible(conn, mentor, handoff) == 1, "Approved mentor is blocked.")

    conn.execute(
        "UPDATE public.mentors SET active = FALSE WHERE user_id = %s", (mentor,)
    )
    require(visible(conn, mentor, handoff) == 0, "Inactive mentor has access.")

    conn.execute(
        "UPDATE public.mentors SET active = TRUE WHERE user_id = %s", (mentor,)
    )
    conn.execute(
        "UPDATE public.mentor_handoffs SET status = 'withdrawn' WHERE id = %s",
        (handoff,),
    )
    require(visible(conn, mentor, handoff) == 0, "Withdrawn request is visible.")


def main():
    try:
        with psycopg.connect(
            settings.DATABASE_URL, autocommit=True, connect_timeout=10
        ) as conn:
            with conn.transaction(force_rollback=True):
                conn.execute("SET LOCAL lock_timeout = '5s'")
                audit(conn)
                check(conn)
        print("MENTOR AUTHORIZATION: PASSED (test rows rolled back)")
    except CheckError as exc:
        raise SystemExit(f"Verification failed: {exc}") from None
    except psycopg.Error as exc:
        raise SystemExit(f"Database error {exc.sqlstate}: {exc.diag.message_primary}") from None


if __name__ == "__main__":
    main()