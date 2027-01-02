import psycopg

from packages.db.config import settings


with psycopg.connect(settings.DATABASE_URL) as conn:

    conn.execute("SET TRANSACTION READ ONLY")

    rows = conn.execute(
        """
        SELECT
            f.full_name,
            f.phone_number,
            f.location,
            u.id IS NOT NULL,
            COUNT(b.id)
        FROM public.founders f
        LEFT JOIN auth.users u ON u.id = f.id
        LEFT JOIN public.businesses b
            ON b.founder_id = f.id
        GROUP BY f.id, u.id
        ORDER BY f.created_at
        """
    ).fetchall()

    print("===== FOUNDER REGISTRATION STATUS =====")

    for i, (name, phone, location, auth, count) in enumerate(rows, 1):

        print(f"\nFounder {i}")
        print("Demo founder:", phone == "919999999999")
        print("Name available:", bool(name))
        print("Phone available:", bool(phone))
        print("Location available:", bool(location))
        print("Auth linked:", auth)
        print("Business count:", count)
        print("Registration valid:", bool(
            name and phone and location and auth and count == 1
        ))

    print("\nTotal founders:", len(rows))
    print("Database unchanged.")