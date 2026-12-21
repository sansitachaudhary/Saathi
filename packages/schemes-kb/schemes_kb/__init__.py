
"""Government scheme knowledge base for Saathi."""

from .models import (
    FounderProfile,
    Scheme,
    SchemeSource,
)

from .loader import (
    load_scheme,
    load_schemes,
    get_scheme,
)

from .eligibility import (
    EligibilityResult,
    check_eligibility,
    match_schemes,
)

from .search import search


__version__ = "0.1.0"


__all__ = [
    "FounderProfile",
    "Scheme",
    "SchemeSource",
    "EligibilityResult",
    "load_scheme",
    "load_schemes",
    "get_scheme",
    "check_eligibility",
    "match_schemes",
    "search",
]
