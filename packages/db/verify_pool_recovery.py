from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

import psycopg

from packages.db.connection import (
    get_connection,
    get_pool,
    close_pool,
)


def read_query(number):

    with get_connection() as conn:

        conn.execute("SET TRANSACTION READ ONLY")

        row = conn.execute(
            "SELECT %s::integer",
            (number,),
        ).fetchone()

        return row[0]


def main():

    try:

        started = perf_counter()

        with ThreadPoolExecutor(max_workers=10) as executor:

            results = list(executor.map(read_query, range(30)))

        assert results == list(range(30))
        assert get_pool().get_stats()["pool_size"] <= 5

        print("Concurrent queries: PASSED (30/30)")
        print("Pool size limit: PASSED")
        print(f"Elapsed: {perf_counter() - started:.2f}s")

        try:

            with get_connection() as conn:

                conn.execute("SET TRANSACTION READ ONLY")
                conn.execute("SELECT 1 / 0")

        except psycopg.errors.DivisionByZero:
            pass

        else:
            raise AssertionError("Expected test query to fail")

        assert read_query(42) == 42

        print("Rollback recovery: PASSED")

        close_pool()

        with get_connection() as borrowed:

            borrowed.execute("SET TRANSACTION READ ONLY")

            assert borrowed.execute(
                "SELECT 1"
            ).fetchone() == (1,)

        borrowed.close()

        with get_connection() as recovered:

            recovered.execute("SET TRANSACTION READ ONLY")

            assert recovered is not borrowed

            assert recovered.execute(
                "SELECT 1"
            ).fetchone() == (1,)

        print("Closed idle connection recovery: PASSED")

        print("\nALL TESTS PASSED")

    finally:
        close_pool()


if __name__ == "__main__":
    main()
