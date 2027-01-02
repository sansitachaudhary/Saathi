import os

import psycopg
from dotenv import load_dotenv

load_dotenv()

database_url = os.getenv("DATABASE_URL")

if not database_url:
    raise RuntimeError("DATABASE_URL is missing from .env")

query = """
SELECT
    f.full_name,
    f.phone_number,
    f.location,
    b.business_name,
    b.business_type,
    b.starting_capital,
    COUNT(b.id) OVER (
        PARTITION BY f.id
    ) AS business_count
FROM public.founders f
LEFT JOIN public.businesses b
    ON b.founder_id = f.id
WHERE f.phone_number IN (
    '9999999999',
    '919999999999'
);
"""

with psycopg.connect(database_url, connect_timeout=10) as conn:
    print("Database connected successfully!")

    with conn.cursor() as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        cur.execute(query)
        rows = cur.fetchall()

        if not rows:
            print("Demo founder does not exist.")
        else:
            print("Demo founder records found:")

            for row in rows:
                print("Founder:", row[0])
                print("Phone:", row[1])
                print("Location:", row[2])
                print("Business:", row[3])
                print("Business type:", row[4])
                print("Starting capital:", row[5])
                print("Business count:", row[6])
                print("-" * 40)