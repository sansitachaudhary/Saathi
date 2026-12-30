
"""Prepare a mentor handoff for founder approval."""

from app.services.founder_lookup import FounderDetails
from app.services.mentor_handoff import HandoffRequest
from typing import Optional

ALLOWED_NEEDS = {
    "funding": "Help understanding business funding options",
    "registration": "Help with business registration",
    "marketing": "Help finding customers and marketing",
    "business": "Help starting or managing a business",
    "ledger": "Help understanding business accounts",
    "other": "General business mentoring",
}


def build_handoff_request(
    founder: FounderDetails,
    need: str,
    consent_given: bool,
    ledger_consent: bool = False,
    ledger_highlights: Optional[list[str]] = None,
) -> HandoffRequest:

    if need not in ALLOWED_NEEDS:
        raise ValueError("Invalid mentoring category.")

    highlights = ledger_highlights or []

    return HandoffRequest(
        founder_id=founder.founder_id,
        founder_first_name=founder.first_name,
        business=founder.business_name,
        location=founder.location,
        need=ALLOWED_NEEDS[need],
        consent_given=consent_given,
        ledger_consent=ledger_consent,
        ledger_highlights=highlights,
    )


def format_summary(request: HandoffRequest) -> str:
    """Show the exact proposed mentor-facing summary."""

    lines = [
        f"Naam: {request.founder_first_name}",
        f"Business: {request.business}",
        f"Location: {request.location}",
        f"Madad: {request.need}",
    ]

    if request.ledger_consent and request.ledger_highlights:
        lines.append(
            f"Ledger: {request.ledger_highlights[0]}"
        )

    return "\n".join(lines)


def build_approval_message(
    request: HandoffRequest,
) -> str:

    summary = format_summary(request)

    return (
        "Mentor ko yeh jaankari bheji jayegi:\n\n"
        f"{summary}\n\n"
        "Kripya check karein ki ismein koi private "
        "ya sensitive jaankari nahi hai.\n\n"
        "Kya aap is summary ko approve karte hain?\n"
        "1. Haan, approve karein\n"
        "2. Nahi, cancel karein\n\n"
        "Mentor request abhi submit nahi hui hai."
    )


def get_need_options() -> str:

    return (
        "Aapko kis cheez mein mentor ki madad chahiye?\n\n"
        "1. Funding ya loan\n"
        "2. Business registration\n"
        "3. Marketing aur customers\n"
        "4. Business planning\n"
        "5. Business accounts\n"
        "6. Other business help"
    )


def parse_need_option(text: str) -> str:

    options = {
        "1": "funding",
        "2": "registration",
        "3": "marketing",
        "4": "business",
        "5": "ledger",
        "6": "other",
    }

    answer = text.strip().casefold()

    if answer in options:
        return options[answer]

    if answer in ALLOWED_NEEDS:
        return answer

    raise ValueError("Invalid mentoring option.")
