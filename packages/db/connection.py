
import psycopg
from packages.db.config import settings


def get_connection():
    """
    Create and return a PostgreSQL database connection.
    """
    if not settings.DATABASE_URL:
        raise ValueError("DATABASE_URL is missing from .env")

    return psycopg.connect(settings.DATABASE_URL)
