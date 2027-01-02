import psycopg

from packages.db.config import settings


TABLES = [
    "founders",
    "businesses",
    "transactions",
    "weekly_reports",
    "mentor_handoffs",
    "mentors",
]


with psycopg.connect(
    settings.DATABASE_URL,
    connect_timeout=10,
) as conn:

    conn.execute("SET TRANSACTION READ ONLY")

    rows = conn.execute(
        """
        SELECT c.relname, c.relrowsecurity
        FROM pg_class c
        JOIN pg_namespace n
            ON n.oid = c.relnamespace
        WHERE n.nspname = 'public'
          AND c.relname = ANY(%s)
          AND c.relkind IN ('r', 'p')
        """,
        (TABLES,),
    ).fetchall()

    existing = dict(rows)

    print("\n===== TABLE AND RLS STATUS =====")

    for table in TABLES:
        if table not in existing:
            print(f"{table}: MISSING")
        elif existing[table]:
            print(f"{table}: EXISTS | RLS ENABLED")
        else:
            print(f"{table}: EXISTS | RLS DISABLED")

    print("\n===== EXISTING ACCESS POLICIES =====")

    policies = conn.execute(
        """
        SELECT tablename, policyname, cmd, roles
        FROM pg_policies
        WHERE schemaname = 'public'
          AND tablename = ANY(%s)
        ORDER BY tablename, policyname
        """,
        (TABLES,),
    ).fetchall()

    for table, policy, command, roles in policies:
        print(f"{table} | {policy} | {command} | {roles}")

    print("\nDiagnostic completed. Database unchanged.")