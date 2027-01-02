import os
import sys
from pathlib import Path
from time import perf_counter
from statistics import mean

import psycopg
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

load_dotenv(Path(__file__).resolve().parent / ".env")

from packages.db.connection import get_connection, close_pool


DATABASE_URL = os.getenv("DATABASE_URL")
ITERATIONS = 5

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing")


def run_query(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT 1")
        return cur.fetchone()


def benchmark_fresh():
    timings = []

    for i in range(ITERATIONS):
        start = perf_counter()

        with psycopg.connect(
            DATABASE_URL,
            connect_timeout=10,
        ) as conn:
            run_query(conn)

        elapsed = perf_counter() - start
        timings.append(elapsed)

        print(f"Fresh {i + 1}: {elapsed:.3f}s")

    return timings


def benchmark_pooled():
    timings = []

    start = perf_counter()

    with get_connection() as conn:
        run_query(conn)

    print(
        f"Pool warm-up: "
        f"{perf_counter() - start:.3f}s"
    )

    for i in range(ITERATIONS):
        start = perf_counter()

        with get_connection() as conn:
            run_query(conn)

        elapsed = perf_counter() - start
        timings.append(elapsed)

        print(f"Pooled {i + 1}: {elapsed:.3f}s")

    return timings


def main():
    try:
        print("\n===== FRESH CONNECTIONS =====")
        fresh = benchmark_fresh()

        print("\n===== POOLED CONNECTIONS =====")
        pooled = benchmark_pooled()

        old_avg = mean(fresh)
        new_avg = mean(pooled)

        improvement = (
            (old_avg - new_avg) / old_avg
        ) * 100

        print("\n===== FINAL RESULTS =====")
        print(f"Fresh average: {old_avg:.3f}s")
        print(f"Pooled average: {new_avg:.3f}s")
        print(f"Time reduction: {improvement:.2f}%")
        print(f"Speedup: {old_avg / new_avg:.2f}x")

    finally:
        close_pool()


if __name__ == "__main__":
    main()