import argparse
from pathlib import Path

import psycopg

from packages.db.config import settings
from packages.db.member3 import (
    audit,
    verify_access,
    CheckError,
)


parser = argparse.ArgumentParser()
parser.add_argument("--apply", action="store_true")
args = parser.parse_args()

migration = (
    Path(__file__).resolve().parent
    / "migrations"
    / "006_authenticated_read_access.sql"
)

try:
    with psycopg.connect(
        settings.DATABASE_URL,
        autocommit=True,
        connect_timeout=10,
    ) as conn:

        with conn.transaction(
            force_rollback=not args.apply
        ):

            conn.execute("SET LOCAL lock_timeout = '5s'")
            conn.execute("SET LOCAL statement_timeout = '30s'")

            audit(conn)

            conn.execute(
                migration.read_text(encoding="utf-8")
            )

            numbers = [
                row[0]
                for row in conn.execute(
                    """
                    SELECT phone_number
                    FROM public.founders
                    ORDER BY created_at
                    """
                ).fetchall()
            ]

            verify_access(conn, numbers)

            print("SELECT permissions: PASSED")
            print("Row Level Security: PASSED")
            print("Founder isolation: PASSED")
            print("Transaction isolation: PASSED")
            print("Weekly report isolation: PASSED")
            print("Mentor access: PASSED")
            print("Founders verified:", len(numbers))

        if args.apply:
            print("Migration committed successfully.")
        else:
            print("Preview passed. Changes rolled back.")

except CheckError as exc:
    print("Verification failed:", str(exc))

except psycopg.Error as exc:
    print("SQL state:", exc.sqlstate)
    print("Reason:", exc.diag.message_primary)
