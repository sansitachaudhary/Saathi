import argparse
import re
from dataclasses import dataclass
from getpass import getpass
from uuid import UUID

import psycopg

from packages.db.config import settings


class CheckError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise CheckError(message)


def phone(value):
    require(
        re.fullmatch(r"[1-9][0-9]{7,14}", value)
        and (not value.startswith("91") or len(value) == 12),
        "Use country code and digits only.",
    )
    return value


@dataclass(frozen=True)
class Profile:
    uid: UUID
    number: str
    name: str
    location: str
    business: str
    category: str

    def validate(self):
        phone(self.number)

        for value, limit in [
            (self.name, 200),
            (self.location, 200),
            (self.business, 200),
            (self.category, 100),
        ]:
            require(
                0 < len(value.strip()) <= limit
                and value == value.strip(),
                "Invalid or missing founder/business details.",
            )


def verify(conn, numbers):
    require(
        len(numbers) == len(set(numbers)) and numbers,
        "Phone numbers must be distinct.",
    )

    founder_ids = set()
    business_ids = set()

    for number in numbers:
        rows = conn.execute(
            """
            SELECT
                f.id,
                b.id,
                f.full_name,
                f.location,
                b.business_name,
                f.phone_number
            FROM public.founders f
            JOIN auth.users u ON u.id = f.id
            LEFT JOIN public.businesses b
                ON b.founder_id = f.id
            WHERE regexp_replace(
                f.phone_number, '[^0-9]', '', 'g'
            ) = %s
            """,
            (phone(number),),
        ).fetchall()

        require(
            len(rows) == 1
            and rows[0][1]
            and rows[0][5] == number
            and all(
                (value or "").strip()
                for value in rows[0][2:5]
            ),
            "Expected one complete founder and exactly one business.",
        )

        founder_ids.add(rows[0][0])
        business_ids.add(rows[0][1])

    require(
        len(founder_ids) == len(business_ids) == len(numbers),
        "Shared founder or business detected.",
    )


def register(conn, first, profiles, apply=False):
    require(
        len(profiles) == 2
        and len({p.uid for p in profiles}) == 2,
        "Two distinct verified Auth IDs are required.",
    )

    numbers = [phone(first)] + [
        phone(p.number) for p in profiles
    ]

    require(
        len(set(numbers)) == 3,
        "Three distinct phone numbers are required.",
    )

    created = 0

    with conn.transaction():

        if apply:
            conn.execute("SET LOCAL lock_timeout = '5s'")

            conn.execute(
                """
                LOCK TABLE public.founders,
                           public.businesses
                IN SHARE ROW EXCLUSIVE MODE
                """
            )

        verify(conn, [first])

        for profile in profiles:
            profile.validate()

            auth_user = conn.execute(
                """
                SELECT phone
                FROM auth.users
                WHERE id = %s
                """,
                (profile.uid,),
            ).fetchone()

            require(
                auth_user is not None,
                "Auth user does not exist.",
            )

            require(
                not auth_user[0]
                or auth_user[0].lstrip("+") == profile.number,
                "Auth phone differs from the supplied phone.",
            )

            existing = conn.execute(
                """
                SELECT
                    f.id,
                    f.phone_number,
                    f.full_name,
                    f.location,
                    b.business_name,
                    b.business_type
                FROM public.founders f
                LEFT JOIN public.businesses b
                    ON b.founder_id = f.id
                WHERE f.id = %s
                   OR regexp_replace(
                       f.phone_number, '[^0-9]', '', 'g'
                   ) = %s
                """,
                (profile.uid, profile.number),
            ).fetchall()

            if existing:
                require(
                    existing == [
                        (
                            profile.uid,
                            profile.number,
                            profile.name,
                            profile.location,
                            profile.business,
                            profile.category,
                        )
                    ],
                    "Existing registration conflicts. No changes applied.",
                )

                continue

            created += 1

            if apply:
                conn.execute(
                    """
                    INSERT INTO public.founders (
                        id,
                        phone_number,
                        full_name,
                        location
                    )
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        profile.uid,
                        profile.number,
                        profile.name,
                        profile.location,
                    ),
                )

                conn.execute(
                    """
                    INSERT INTO public.businesses (
                        founder_id,
                        business_name,
                        business_type
                    )
                    VALUES (%s, %s, %s)
                    """,
                    (
                        profile.uid,
                        profile.business,
                        profile.category,
                    ),
                )

        if apply:
            verify(conn, numbers)

    return created


def audit(conn):
    owner = "(founder_id = auth.uid())"
    own = "(id = auth.uid())"

    assigned = (
        "((mentor_id = auth.uid()) "
        "AND (status <> 'withdrawn'::text) AND (EXISTS ( SELECT 1 "
        "FROM mentors m WHERE ((m.user_id = auth.uid()) AND m.active))))"
    )

    def scoped(table):
        return (
            "(EXISTS ( SELECT 1 FROM businesses "
            f"WHERE ((businesses.id = {table}.business_id) "
            "AND (businesses.founder_id = auth.uid()))))"
        )

    expected = [
        ("founders", "SELECT", own, None),
        ("founders", "INSERT", None, own),
        ("founders", "UPDATE", own, own),
        ("businesses", "ALL", owner, owner),
        (
            "transactions",
            "ALL",
            scoped("transactions"),
            scoped("transactions"),
        ),
        (
            "weekly_reports",
            "SELECT",
            scoped("weekly_reports"),
            None,
        ),
        ("mentor_handoffs", "SELECT", owner, None),
        ("mentor_handoffs", "SELECT", assigned, None),
        ("mentors", "SELECT", "(user_id = auth.uid())", None),
    ]

    tables = sorted({row[0] for row in expected})

    enabled = conn.execute(
        """
        SELECT relname
        FROM pg_class
        WHERE relnamespace = 'public'::regnamespace
          AND relname = ANY(%s)
          AND relrowsecurity
        """,
        (tables,),
    ).fetchall()

    require(
        sorted(row[0] for row in enabled) == tables,
        "Missing table or RLS disabled. Review migrations.",
    )

    role = conn.execute(
        """
        SELECT rolsuper, rolbypassrls
        FROM pg_roles
        WHERE rolname = 'authenticated'
        """
    ).fetchone()

    require(
        role == (False, False),
        "Check authenticated role privileges.",
    )

    def normalize(value):
        return re.sub(
            r"\s+",
            "",
            (value or "").replace(
                "public.businesses", "businesses"
            ),
        )

    actual = conn.execute(
        """
        SELECT
            tablename,
            cmd,
            qual,
            with_check,
            roles,
            permissive
        FROM pg_policies
        WHERE schemaname = 'public'
          AND tablename = ANY(%s)
        """,
        (tables,),
    ).fetchall()

    require(
        all(
            row[4:] == (["authenticated"], "PERMISSIVE")
            for row in actual
        ),
        "Unexpected policy role or mode.",
    )

    def policies(rows):
        return sorted(
            (
                table,
                command,
                normalize(qual),
                normalize(check),
            )
            for table, command, qual, check, *_ in rows
        )

    require(
        policies(expected) == policies(actual),
        "Policy mismatch. Review migrations.",
    )

    columns = dict(
        conn.execute(
            """
            SELECT column_name, is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = 'mentor_handoffs'
            """
        ).fetchall()
    )

    required = (
        "id founder_id founder_first_name business "
        "location need ledger_highlights consent_given "
        "ledger_consent status created_at updated_at"
    )

    require(
        columns.get("mentor_id") == "YES"
        and all(
            columns.get(column) == "NO"
            for column in required.split()
        ),
        "Mentor table columns or nullability differ.",
    )

    constraints = {
        row[0].replace("public.founders", "founders")
        for row in conn.execute(
            """
            SELECT pg_get_constraintdef(oid)
            FROM pg_constraint
            WHERE conrelid =
                'public.mentor_handoffs'::regclass
              AND convalidated
            """
        )
    }

    require(
        {
            "PRIMARY KEY (id)",
            "FOREIGN KEY (founder_id) REFERENCES founders(id) ON DELETE RESTRICT",
            "FOREIGN KEY (mentor_id) REFERENCES auth.users(id) ON DELETE SET NULL",
            "CHECK ((consent_given = true))",
            "CHECK (((ledger_consent = true) OR (cardinality(ledger_highlights) = 0)))",
            "CHECK ((status = ANY (ARRAY['pending'::text, 'accepted'::text, 'declined'::text, 'done'::text, 'withdrawn'::text])))",
        }
        <= constraints,
        "Mentor keys, status or consent constraints differ.",
    )


def verify_access(conn, numbers):
    audit(conn)
    verify(conn, numbers)

    for index, number in enumerate(numbers, 1):

        uid, bid = conn.execute(
            """
            SELECT f.id, b.id
            FROM public.founders f
            JOIN public.businesses b
                ON b.founder_id = f.id
            WHERE phone_number = %s
            """,
            (number,),
        ).fetchone()

        approved = conn.execute(
            "SELECT EXISTS (SELECT 1 FROM public.mentors "
            "WHERE user_id = %s AND active)",
            (uid,),
        ).fetchone()[0]

        own_mentor_rows = conn.execute(
            "SELECT COUNT(*) FROM public.mentors WHERE user_id = %s",
            (uid,),
        ).fetchone()[0]

        counts = conn.execute(
            """
            SELECT
                (
                    SELECT COUNT(*)
                    FROM public.transactions
                    WHERE business_id = %s
                ),
                (
                    SELECT COUNT(*)
                    FROM public.weekly_reports
                    WHERE business_id = %s
                ),
                (
                    SELECT COUNT(*)
                    FROM public.mentor_handoffs
                    WHERE founder_id = %s
                       OR (
                           %s
                           AND mentor_id = %s
                           AND status <> 'withdrawn'
                       )
                )
            """,
            (bid, bid, uid, approved, uid),
        ).fetchone()

        with conn.transaction(force_rollback=True):

            conn.execute("SET LOCAL ROLE authenticated")

            conn.execute(
                """
                SELECT set_config(
                    'request.jwt.claim.sub', %s, true
                )
                """,
                (str(uid),),
            )

            conn.execute(
                """
                SELECT set_config(
                    'request.jwt.claims',
                    json_build_object(
                        'sub', %s::text,
                        'role', 'authenticated'
                    )::text,
                    true
                )
                """,
                (str(uid),),
            )

            visible = conn.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM public.transactions),
                    (SELECT COUNT(*) FROM public.weekly_reports),
                    (SELECT COUNT(*) FROM public.mentor_handoffs),
                    (
                        SELECT COUNT(*)
                        FROM public.transactions
                        WHERE business_id <> %s
                    ),
                    (
                        SELECT COUNT(*)
                        FROM public.weekly_reports
                        WHERE business_id <> %s
                    ),
                    (
                        SELECT COUNT(*)
                        FROM public.mentor_handoffs
                        WHERE founder_id <> %s
                        AND (
                            NOT %s
                            OR mentor_id IS DISTINCT FROM %s
                            OR status = 'withdrawn'
                        )
                    )
                """,
                (bid, bid, uid, approved, uid),
            ).fetchone()

            require(
                visible == (*counts, 0, 0, 0)
                and conn.execute(
                    "SELECT COUNT(*), COUNT(*) FILTER (WHERE user_id = %s) "
                    "FROM public.mentors",
                    (uid,),
                ).fetchone() == (own_mentor_rows, own_mentor_rows)
                and conn.execute(
                    "SELECT id FROM public.founders"
                ).fetchall() == [(uid,)]
                and conn.execute(
                    "SELECT id FROM public.businesses"
                ).fetchall() == [(bid,)],
                f"Access mismatch for founder {index}.",
            )


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "command",
        choices=["audit", "register", "verify"],
    )

    args = parser.parse_args()

    require(
        settings.DATABASE_URL,
        "DATABASE_URL missing from configuration.",
    )

    if args.command == "register":
        first = getpass(
            "Existing founder phone with country code: "
        )

        profiles = []

        for number in (2, 3):
            print(f"\n===== FOUNDER {number} =====")

            profiles.append(
                Profile(
                    UUID(getpass("Verified Auth UUID: ")),
                    getpass("Phone with country code: "),
                    input("Full name: ").strip(),
                    input("Location: ").strip(),
                    input("Business name: ").strip(),
                    input("Business type: ").strip(),
                )
            )

    elif args.command == "verify":
        numbers = [
            getpass(f"Founder {i} phone: ")
            for i in range(1, 4)
        ]

    with psycopg.connect(
        settings.DATABASE_URL,
        autocommit=True,
        connect_timeout=10,
    ) as conn:

        with conn.transaction():

            conn.execute(
                """
                SET TRANSACTION ISOLATION LEVEL
                REPEATABLE READ, READ ONLY
                """
            )

            if args.command == "audit":
                audit(conn)

                print("===== DATABASE AUDIT PASSED =====")
                print("All six table policies verified.")
                print("Mentor schema and consent checks passed.")
                return

            if args.command == "verify":
                verify_access(conn, numbers)

                print("===== VERIFICATION PASSED =====")
                print("Three founders verified.")
                print("Exactly one business per founder.")
                print("Data isolation verified.")
                return

            count = register(conn, first, profiles)

        print(f"New registrations: {count}")
        print(f"Existing exact matches: {2 - count}")

        if input("Type APPLY to register: ") != "APPLY":
            print("Cancelled without changes.")
            return

        count = register(conn, first, profiles, apply=True)

        print("===== REGISTRATION COMPLETE =====")
        print(f"Created founder/business pairs: {count}")
        print("All three founders verified.")
        print("Auth users unchanged.")


if __name__ == "__main__":
    try:
        main()

    except CheckError as exc:
        raise SystemExit(str(exc)) from None

    except (KeyboardInterrupt, EOFError, ValueError):
        raise SystemExit(
            "Invalid input or operation cancelled."
        ) from None

    except psycopg.Error:
        raise SystemExit(
            "Database operation failed. Check database access."
        ) from None