
from packages.db.connection import get_connection

print("Starting Saathi database connection test...")

try:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT version();")
            result = cur.fetchone()

            print("Connected to Supabase successfully!")
            print("PostgreSQL version:", result[0])

except Exception as e:
    print("Database connection failed:", repr(e))
