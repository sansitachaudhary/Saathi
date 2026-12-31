
"""Scheme Navigator service for Saathi."""

import re

from schemes_kb import FounderProfile, match_schemes
from typing import Optional

SCHEME_ALIASES = {
    "udyam": {
        "udyam", "udyog aadhaar", "msme registration",
        "उद्यम", "उद्यम पंजीकरण",
    },
    "mudra": {
        "mudra", "pmmy", "mudra loan",
        "मुद्रा", "मुद्रा लोन",
    },
    "pmegp": {
        "pmegp", "पीएमईजीपी",
        "employment generation programme",
    },
    "gst": {
        "gst", "gst registration", "जीएसटी",
    },
    "fssai": {
        "fssai", "food license", "food licence",
        "food registration", "फूड लाइसेंस",
        "खाद्य लाइसेंस",
    },
}

SCHEME_NAMES = {
    "udyam": "Udyam Registration",
    "mudra": "MUDRA (PMMY)",
    "pmegp": "PMEGP",
    "gst": "GST Registration",
    "fssai": "FSSAI Registration",
}

SCHEME_KEYWORDS = {
    "scheme", "schemes", "yojana", "loan",
    "subsidy", "registration", "funding",
    "license", "licence", "karz",
    "योजना", "लोन", "सब्सिडी", "पंजीकरण",
}


# Amounts said in words: voice notes may give "पाँच सौ" instead of 500.
NUMBER_WORDS = (
    "sau", "hazaar", "hazar", "hajaar", "hajar", "lakh", "pachaas", "pachas",
    "सौ", "हज़ार", "हजार", "लाख", "पचास",
)


def contains_phrase(text: str, phrase: str) -> bool:
    """Match complete words or phrases."""

    return bool(
        re.search(
            rf"(?<!\w){re.escape(phrase)}(?!\w)",
            text,
        )
    )


def detect_scheme_ids(text: str) -> list[str]:
    """Identify explicitly mentioned schemes."""

    normalized = " ".join(text.casefold().split())

    return [
        scheme_id
        for scheme_id, aliases in SCHEME_ALIASES.items()
        if any(
            contains_phrase(normalized, alias)
            for alias in aliases
        )
    ]


def detect_scheme_id(text: str) -> Optional[str]:
    """Return a scheme ID when exactly one is mentioned."""

    matches = detect_scheme_ids(text)

    return matches[0] if len(matches) == 1 else None


def is_expense_intent(text: str) -> bool:
    """Detect explicit completed payment messages."""

    normalized = " ".join(text.casefold().split())

    has_amount = bool(re.search(r"\d", normalized)) or any(
        contains_phrase(normalized, word)
        for word in NUMBER_WORDS
    )

    payment_words = (
        "bhara",
        "bhare",
        "bhari",
        "diya",
        "diye",
        "paid",
        "spent",
        "भरा",
        "भरे",
        "भरी",
        "दिया",
        "दिए",
        "दिये",
        "खर्च किए",
        "खर्च किया",
        "भुगतान किया",
        "जमा किए",
        "जमा किया",
        "di",
        "दी",
        "pay kiya",
        "pay kiye",
        "jama kiya",
        "jama kiye",
        "पे किया",
        "पे किए",
        "पे किये",
        "जमा किये",
    )

    has_payment = any(
        contains_phrase(normalized, word)
        for word in payment_words
    )

    is_question = "?" in normalized or any(
        contains_phrase(normalized, word)
        for word in (
            "how", "kaise", "kab", "kyun", "kya", "kitna", "kitne",
            "कैसे", "कब", "क्या", "कितना", "कितने",
        )
    )

    return has_amount and has_payment and not is_question


def is_scheme_intent(text: str) -> bool:
    """Detect general or specific scheme requests."""

    normalized = " ".join(text.casefold().split())

    if is_expense_intent(normalized):
        return False

    if detect_scheme_ids(normalized):
        return True

    return any(
        contains_phrase(normalized, keyword)
        for keyword in SCHEME_KEYWORDS
    )

def find_verified_matches(
    profile: FounderProfile,
    scheme_id: Optional[str] = None,
):
    """Return only verified and relevant scheme matches."""

    results = match_schemes(
        profile,
        include_drafts=False,
    )

    return [
        result
        for result in results
        if result.scheme.status == "verified"
        and (
            scheme_id is None
            or result.scheme.id == scheme_id
        )
    ]


def unavailable_reply(scheme_id: str) -> str:
    name = SCHEME_NAMES.get(scheme_id, scheme_id)

    return (
        f"Abhi {name} ki verified jaankari "
        "available nahi hai. Kripya baad mein "
        "dobara try karein."
    )


def get_scheme_reply(text: str) -> Optional[str]:
    """Handle initial scheme-related requests."""

    if not is_scheme_intent(text):
        return None

    scheme_ids = detect_scheme_ids(text)

    if len(scheme_ids) > 1:
        return (
            "Aap kis scheme ke baare mein "
            "pehle jaanna chahte hain?"
        )

    scheme_id = detect_scheme_id(text)

    results = find_verified_matches(
        FounderProfile(),
        scheme_id=scheme_id,
    )

    if not results:
        if scheme_id:
            return unavailable_reply(scheme_id)

        return (
            "Main aapki business schemes dhoondhne "
            "mein madad kar sakti hoon. Abhi verified "
            "scheme information available nahi hai."
        )

    return (
        "Main aapko sarkari yojanaon ke baare mein "
        "guide kar sakti hoon.\n\n"
        "Aap kis tarah ka business karte hain?"
    )
