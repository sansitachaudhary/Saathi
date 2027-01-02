import os

import psycopg
from dotenv import load_dotenv

load_dotenv()

database_url = os.getenv("DATABASE_URL")

if not database_url:
    raise RuntimeError("DATABASE_URL is missing")

with psycopg.connect(database_url, connect_timeout=10) as conn:
    with conn.cursor() as cur:
        cur.execute("SET TRANSACTION READ ONLY")

        cur.execute("""
            SELECT COUNT(*)
            FROM auth.users
            WHERE phone IN (%s, %s, %s)
        """, (
            "9999999999",
            "919999999999",
            "+919999999999",
        ))

        count = cur.fetchone()[0]

        print("Matching demo Auth users:", count)