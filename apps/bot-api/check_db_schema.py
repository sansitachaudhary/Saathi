import os

import psycopg
from dotenv import load_dotenv

load_dotenv()

database_url = os.getenv("DATABASE_URL")

if not database_url:
    raise RuntimeError("DATABASE_URL is missing from .env")

with psycopg.connect(database_url, connect_timeout=10) as conn:
    with conn.cursor() as cur:
        cur.execute("SET TRANSACTION READ ONLY")

        for table in ("founders", "businesses"):
            print(f"\n===== {table.upper()} TABLE =====")

            cur.execute("""
                SELECT
                    column_name,
                    data_type,
                    is_nullable,
                    column_default
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = %s
                ORDER BY ordinal_position
            """, (table,))

            for row in cur.fetchall():
                print(row)

        print("\n===== TABLE CONSTRAINTS =====")

        cur.execute("""
            SELECT
                conrelid::regclass::text,
                conname,
                pg_get_constraintdef(oid)
            FROM pg_constraint
            WHERE conrelid IN (
                'public.founders'::regclass,
                'public.businesses'::regclass
            )
        """)

        for row in cur.fetchall():
            print(row)