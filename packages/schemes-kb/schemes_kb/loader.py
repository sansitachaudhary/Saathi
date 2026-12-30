
from pathlib import Path
from typing import Optional

import yaml

from .models import Scheme


DATA_DIR = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "schemes"
)


def load_scheme(file_path: Path) -> Optional[Scheme]:
    """Read and validate a single YAML scheme file."""

    file_path = Path(file_path)

    with file_path.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file)

    # Skip empty YAML files.
    if data is None:
        return None

    return Scheme.model_validate(data)


def load_schemes(
    include_drafts: bool = False,
) -> list[Scheme]:
    """Load all available government schemes."""

    schemes = []

    if not DATA_DIR.is_dir():
        raise FileNotFoundError(
            f"Scheme directory not found: {DATA_DIR}"
        )

    for file_path in sorted(DATA_DIR.glob("*.yaml")):

        scheme = load_scheme(file_path)

        if scheme is None:
            continue

        if scheme.status == "verified" or include_drafts:
            schemes.append(scheme)

    return schemes


def get_scheme(
    scheme_id: str,
    include_drafts: bool = False,
) -> Optional[Scheme]:
    """Find a scheme using its unique ID."""

    for scheme in load_schemes(include_drafts):
        if scheme.id.lower() == scheme_id.strip().lower():
            return scheme

    return None
