"""Live tests read keys from apps/bot-api/.env (git-ignored) if they aren't already set.
Values are put in the environment only; nothing is printed."""
import os
from pathlib import Path

_ENV = Path(__file__).resolve().parents[3] / "apps" / "bot-api" / ".env"

if _ENV.exists():
    for line in _ENV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            if value.strip():
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
