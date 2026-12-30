
"""Dynamic scheme eligibility assessment for Saathi."""

from dataclasses import dataclass
from typing import Optional
from schemes_kb import (
    FounderProfile,
    EligibilityResult,
    check_eligibility,
    load_schemes,
)

from app.services.scheme_questions import (
    Question,
    get_next_question,
)

from app.services.scheme_navigator import (
    unavailable_reply,
)


@dataclass(frozen=True)
class Assessment:
    """Result of one eligibility assessment step."""

    status: str
    reply: str
    question: Optional[Question] = None
    result: Optional[EligibilityResult] = None


def get_verified_scheme(scheme_id: str):
    """Load only the requested verified scheme."""

    schemes = load_schemes(
        include_drafts=False
    )

    for scheme in schemes:
        if (
            scheme.id == scheme_id
            and scheme.status == "verified"
        ):
            return scheme

    return None


def build_profile(data: dict) -> FounderProfile:
    """Extract profile fields from conversation state."""

    allowed_fields = FounderProfile.model_fields

    profile_data = {
        key: value
        for key, value in data.items()
        if key in allowed_fields
    }

    return FounderProfile(**profile_data)


def format_assessment(
    result: EligibilityResult,
) -> str:
    """Build a cautious preliminary assessment."""

    if result.scheme.status != "verified":
        return unavailable_reply(result.scheme.id)

    lines = [
        result.scheme.name,
        "",
    ]

    if result.status == "potential_match":
        lines.append(
            "Aapki di hui jaankari ke hisaab se "
            "ye scheme aapke business ke liye "
            "potential match ho sakti hai."
        )

    elif result.status == "not_eligible":
        lines.append(
            "Abhi di hui jaankari ke hisaab se "
            "aap kuch preliminary requirements "
            "poori nahi karte hain."
        )

    else:
        lines.append(
            "Eligibility confirm karne ke liye "
            "additional official checks zaroori hain."
        )

    if result.reasons:
        lines.extend(["", "Assessment details:"])

        for reason in result.reasons:
            lines.append(f"- {reason}")

    if result.missing_fields:
        lines.extend([
            "",
            "Kuch requirements ko manually "
            "verify karna zaroori hai.",
        ])

    lines.extend([
        "",
        "Yeh preliminary assessment hai. "
        "Final eligibility aur approval "
        "official authority decide karegi.",
        "",
        f"Official source: {result.scheme.source.url}",
    ])

    return "\n".join(lines)


def assess_scheme(
    scheme_id: str,
    profile: FounderProfile,
) -> Assessment:
    """Assess a verified scheme and select the next step."""

    scheme = get_verified_scheme(scheme_id)

    if scheme is None or scheme.status != "verified":
        return Assessment(
            status="unavailable",
            reply=unavailable_reply(scheme_id),
        )

    result = check_eligibility(
        profile,
        scheme,
    )

    # Stop when a preliminary exclusion is identified.
    if result.status == "not_eligible":
        return Assessment(
            status="not_eligible",
            reply=format_assessment(result),
            result=result,
        )

    # Ask only questions that are still unanswered.
    question = get_next_question(
        result.missing_fields,
        profile,
    )

    if question is not None:
        return Assessment(
            status="ask_question",
            reply=question.prompt,
            question=question,
            result=result,
        )

    # Missing fields that cannot be collected
    # automatically require manual review.
    if result.missing_fields:
        return Assessment(
            status="manual_review",
            reply=format_assessment(result),
            result=result,
        )

    if result.status == "potential_match":
        return Assessment(
            status="potential_match",
            reply=format_assessment(result),
            result=result,
        )

    # Some schemes always require official checks.
    return Assessment(
        status="manual_review",
        reply=format_assessment(result),
        result=result,
    )
