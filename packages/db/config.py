import os
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[2]

ROOT_ENV = ROOT_DIR / ".env"
BOT_ENV = ROOT_DIR / "apps" / "bot-api" / ".env"

# Load shared project configuration.
load_dotenv(ROOT_ENV, override=False)

# Load bot-specific configuration as a fallback.
load_dotenv(BOT_ENV, override=False)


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