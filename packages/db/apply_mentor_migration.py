import argparse
import hashlib
from pathlib import Path

import psycopg

from packages.db.config import settings
from packages.db.member3 import audit, CheckError


parser = argparse.ArgumentParser()
parser.add_argument("--apply", action="store_true")
args = parser.parse_args()

migration = (
    Path(__file__).resolve().parent
    / "migrations"
    / "002_mentor_handoffs.sql"
)

sql = migration.read_text(encoding="utf-8")

expected_hash = (
    "17a22890cb8e2a77b80be279ce982a64b"
    "5aa9121eb6200f60c3a81d3b87df9f5"
)

if hashlib.sha256(sql.encode("utf-8")).hexdigest() != expected_hash:
    raise SystemExit(
        "Migration differs from the reviewed version."
    )

try:
    with psycopg.connect(
        settings.DATABASE_URL,
        autocommit=True,
        connect_timeout=10,
    ) as conn:

        with conn.transaction(force_rollback=not args.apply):

            conn.execute("SET LOCAL lock_timeout = '5s'")
            conn.execute("SET LOCAL statement_timeout = '30s'")

            exists = conn.execute(
                """
                SELECT to_regclass('public.mentor_handoffs')
                """
            ).fetchone()[0]

            if exists is None:
                conn.execute(sql)
                print("Mentor migration executed.")
            else:
                print("Mentor table already exists.")

            audit(conn)

            print("Mentor schema: PASSED")
            print("Row Level Security: PASSED")
            print("Access policies: PASSED")
            print("Consent constraints: PASSED")

        if args.apply:
            print("Migration committed successfully.")
        else:
            print("Preview completed. Changes rolled back.")

except (psycopg.Error, CheckError):
    raise SystemExit(
        "Migration verification failed. Changes rolled back."
    ) from None