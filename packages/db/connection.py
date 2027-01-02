import atexit
from threading import Lock

from psycopg_pool import ConnectionPool

from packages.db.config import settings


_pool = None
_pool_lock = Lock()


def get_pool():
    """Initialize the connection pool when first needed."""

    global _pool

    with _pool_lock:

        if _pool is None:

            if not settings.DATABASE_URL:

                raise ValueError(
                    "DATABASE_URL is missing from .env"
                )

            pool = ConnectionPool(
                conninfo=settings.DATABASE_URL,
                min_size=1,
                max_size=5,
                timeout=15,
                max_idle=300,
                max_lifetime=1800,
                kwargs={"connect_timeout": 10},
                check=ConnectionPool.check_connection,
                open=False,
            )

            pool.open()

            _pool = pool

        return _pool


def get_connection():
    """Borrow a validated, reusable PostgreSQL connection."""

    return get_pool().connection()


def close_pool():
    """Close database connections during shutdown."""

    global _pool

    with _pool_lock:

        if _pool is not None:

            _pool.close()

            _pool = None


atexit.register(close_pool)