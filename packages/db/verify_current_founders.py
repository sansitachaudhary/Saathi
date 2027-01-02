import psycopg

from packages.db.config import settings
from packages.db.member3 import verify_access, CheckError


try:
    with psycopg.connect(settings.DATABASE_URL) as conn:

        conn.execute(
            """
            SET TRANSACTION ISOLATION LEVEL
            REPEATABLE READ, READ ONLY
            """
        )

        rows = conn.execute(
            """
            SELECT phone_number
            FROM public.founders
            ORDER BY created_at
            """
        ).fetchall()

        numbers = [row[0] for row in rows]

        print("===== AUTHENTICATED SELECT PERMISSIONS =====")

        tables = [
            "founders",
            "businesses",
            "transactions",
            "weekly_reports",
            "mentor_handoffs",
            "mentors",
        ]

        for table in tables:

            allowed = conn.execute(
                """
                SELECT has_table_privilege(
                    'authenticated',
                    %s,
                    'SELECT'
                )
                """,
                (f"public.{table}",),
            ).fetchone()[0]

            print(f"{table}: {'GRANTED' if allowed else 'MISSING'}")

        print("\n===== DATA ISOLATION CHECK =====")

        verify_access(conn, numbers)

        print("Founders checked:", len(numbers))
        print("Business ownership: PASSED")
        print("Transaction isolation: PASSED")
        print("Weekly report isolation: PASSED")
        print("Mentor access: PASSED")

except CheckError as exc:
    print("Verification failed:", str(exc))

except psycopg.Error as exc:
    print("SQL state:", exc.sqlstate)
    print("Reason:", exc.diag.message_primary)

finally:
    print("Database unchanged.")