"""Concurrency tests. Needs TEST_DATABASE_URL pointing to an EMPTY throwaway Postgres."""
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest

from packages.db import connection
from packages.db.ledger.summaries import generate_weekly_report
from packages.db.ledger.transactions import (
    add_transaction,
    confirm_transaction,
    get_transactions,
    reject_transaction,
)

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL not set")

SCHEMA = Path(__file__).resolve().parents[1] / "packages/db/migrations/001_initial_schema.sql"

# Minimal stand-in for what Supabase provides.
SUPABASE_STUB = """
CREATE SCHEMA auth;
CREATE TABLE auth.users (id UUID PRIMARY KEY);
CREATE FUNCTION auth.uid() RETURNS UUID LANGUAGE sql AS 'SELECT NULL::uuid';
DO $$ BEGIN CREATE ROLE authenticated; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
"""

SALE = {"transaction_type": "income", "amount": 100}


@pytest.fixture(scope="module")
def database():
    with psycopg.connect(URL, autocommit=True) as conn:
        if conn.execute("SELECT to_regclass('public.founders')").fetchone()[0]:
            pytest.fail("Database is not empty. Use a throwaway database.")
        conn.execute(SUPABASE_STUB)
        conn.execute(SCHEMA.read_text(encoding="utf-8-sig"))

    old_url = connection.settings.DATABASE_URL
    connection.close_pool()
    connection.settings.DATABASE_URL = URL
    yield
    connection.close_pool()
    connection.settings.DATABASE_URL = old_url


@pytest.fixture
def owner(database):
    founder = uuid4()
    with connection.get_connection() as conn:
        conn.execute("INSERT INTO auth.users VALUES (%s)", (founder,))
        conn.execute("INSERT INTO public.founders (id) VALUES (%s)", (founder,))
        business = conn.execute(
            "INSERT INTO public.businesses (founder_id, business_name) "
            "VALUES (%s, 'Test') RETURNING id",
            (founder,),
        ).fetchone()[0]
    return business, founder


def run_together(*calls):
    def safely(call):
        try:
            return call()
        except ValueError as error:
            return error

    with ThreadPoolExecutor(max_workers=10) as pool:
        return list(pool.map(safely, calls))


def test_concurrent_inserts_are_all_saved(owner):
    results = run_together(*[lambda: add_transaction(*owner, SALE)] * 30)

    assert not [r for r in results if isinstance(r, Exception)]
    assert len(get_transactions(*owner)) == 30


def test_duplicate_confirmations_succeed_once(owner):
    tx = add_transaction(*owner, SALE)[0]

    results = run_together(*[lambda: confirm_transaction(tx, *owner)] * 10)

    assert sum(not isinstance(r, ValueError) for r in results) == 1


def test_confirm_and_reject_race_has_one_winner(owner):
    for _ in range(10):
        tx = add_transaction(*owner, SALE)[0]

        results = run_together(
            lambda: confirm_transaction(tx, *owner),
            lambda: reject_transaction(tx, *owner),
        )

        assert sum(isinstance(r, ValueError) for r in results) == 1


def test_concurrent_reports_make_one_row(owner):
    results = run_together(*[lambda: generate_weekly_report(*owner)] * 10)

    assert len({r["saved_report"][0] for r in results}) == 1


def test_failed_write_is_rolled_back(owner):
    with pytest.raises(psycopg.errors.DivisionByZero):
        with connection.get_connection() as conn:
            conn.execute(
                "INSERT INTO public.transactions "
                "(business_id, transaction_type, amount) VALUES (%s, 'income', 5)",
                (owner[0],),
            )
            conn.execute("SELECT 1 / 0")

    assert get_transactions(*owner) == []