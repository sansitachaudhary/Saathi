
import os
from dotenv import load_dotenv

# Load environment variables from the root .env file
from pathlib import Path

ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ROOT_ENV)


class Settings:
    """Application configuration for Saathi."""

    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")

    def validate(self):
        """Check whether required environment variables exist."""
        missing = []

        if not self.DATABASE_URL:
            missing.append("DATABASE_URL")

        if not self.SUPABASE_URL:
            missing.append("SUPABASE_URL")

        if not self.SUPABASE_KEY:
            missing.append("SUPABASE_KEY")

        if missing:
            raise ValueError(
                f"Missing environment variables: {', '.join(missing)}"
            )


settings = Settings()
