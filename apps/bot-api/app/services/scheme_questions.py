
"""Dynamic eligibility questionnaire for Saathi."""

import math
import re

from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError
from schemes_kb import FounderProfile
from typing import Any, Optional

@dataclass(frozen=True)
class Question:
    field: str
    prompt: str
    kind: str
    options: Optional[dict[str, Any]] = None


YES_NO = {
    "1": True,
    "2": False,
    "yes": True,
    "no": False,
    "haan": True,
    "ha": True,
    "nahi": False,
    "nahin": False,
    "हाँ": True,
    "नहीं": False,
}


QUESTIONS = {
    "age": Question(
        field="age",
        prompt="Aapki umar kitni hai? (Years mein)",
        kind="integer",
    ),

    "state": Question(
        field="state",
        prompt="Aapka business kis state mein hai?",
        kind="text",
    ),

    "business_type": Question(
        field="business_type",
        prompt=(
            "Aap kis tarah ka business karte hain?\n"
            "1. Manufacturing\n"
            "2. Service\n"
            "3. Trading"
        ),
        kind="choice",
        options={
            "1": "manufacturing",
            "2": "service",
            "3": "trading",
        },
    ),

    "business_structure": Question(
        field="business_structure",
        prompt=(
            "Aapke business ka structure kya hai?\n"
            "1. Sole proprietorship\n"
            "2. Partnership\n"
            "3. LLP\n"
            "4. Company\n"
            "5. Other"
        ),
        kind="choice",
        options={
            "1": "sole_proprietorship",
            "2": "partnership",
            "3": "llp",
            "4": "company",
            "5": "other",
        },
    ),

    "is_new_business": Question(
        field="is_new_business",
        prompt=(
            "Kya aapka business naya hai?\n"
            "1. Haan\n"
            "2. Nahi"
        ),
        kind="boolean",
    ),

    "project_cost": Question(
        field="project_cost",
        prompt=(
            "Aapke business project ki estimated "
            "cost kitni hai? (Rupees mein)"
        ),
        kind="amount",
    ),

    "annual_turnover": Question(
        field="annual_turnover",
        prompt=(
            "Aapke business ka annual turnover "
            "kitna hai? (Rupees mein)"
        ),
        kind="amount",
    ),

    "investment_amount": Question(
        field="investment_amount",
        prompt=(
            "Plant, machinery ya equipment mein "
            "investment kitna hai? (Rupees mein)"
        ),
        kind="amount",
    ),

    "loan_amount": Question(
        field="loan_amount",
        prompt=(
            "Aapko kitne amount ka loan chahiye? "
            "(Rupees mein)"
        ),
        kind="amount",
    ),

    "education_level": Question(
        field="education_level",
        prompt=(
            "Aapne kaunsi class tak padhai ki hai?\n"
            "Example: 8, 10, 12\n"
            "Formal schooling nahi hai toh 0 likhein."
        ),
        kind="integer",
    ),

    "has_received_subsidy": Question(
        field="has_received_subsidy",
        prompt=(
            "Kya aapne pehle government subsidy "
            "receive ki hai?\n"
            "1. Haan\n"
            "2. Nahi"
        ),
        kind="boolean",
    ),

    "has_repaid_tarun": Question(
        field="has_repaid_tarun",
        prompt=(
            "Kya aapne pehle liya hua MUDRA "
            "Tarun loan successfully repay kiya hai?\n"
            "1. Haan\n"
            "2. Nahi"
        ),
        kind="boolean",
    ),

    "is_food_business": Question(
        field="is_food_business",
        prompt=(
            "Kya aapka business food se related hai?\n"
            "1. Haan\n"
            "2. Nahi"
        ),
        kind="boolean",
    ),

    "has_gst": Question(
        field="has_gst",
        prompt=(
            "Kya aapke paas GST registration hai?\n"
            "1. Haan\n"
            "2. Nahi"
        ),
        kind="boolean",
    ),

    "has_udyam": Question(
        field="has_udyam",
        prompt=(
            "Kya aapke paas Udyam registration hai?\n"
            "1. Haan\n"
            "2. Nahi"
        ),
        kind="boolean",
    ),

    "has_fssai": Question(
        field="has_fssai",
        prompt=(
            "Kya aapke paas FSSAI registration "
            "ya licence hai?\n"
            "1. Haan\n"
            "2. Nahi"
        ),
        kind="boolean",
    ),

    "supply_type": Question(
        field="supply_type",
        prompt=(
            "Aap kya supply karte hain?\n"
            "1. Goods\n"
            "2. Services\n"
            "3. Dono"
        ),
        kind="choice",
        options={
            "1": "goods",
            "2": "services",
            "3": "both",
        },
    ),
}


def get_question(field: str) -> Optional[Question]:
    """Return a supported eligibility question."""

    return QUESTIONS.get(field)


def get_next_question(
    missing_fields: list[str],
    profile: FounderProfile,
) -> Optional[Question]:
    """Find the next unanswered supported question."""

    for field in missing_fields:
        question = get_question(field)

        if question is None:
            continue

        if getattr(profile, field, None) is None:
            return question

    return None


def parse_amount(text: str) -> float:
    """Parse common Indian currency expressions."""

    value = text.strip().casefold()

    value = re.sub(
        r"^(?:₹|rs\.?|inr)\s*",
        "",
        value,
    )

    value = value.replace(",", "").strip()

    match = re.fullmatch(
        r"(\d+(?:\.\d+)?)\s*"
        r"(k|thousand|hazar|hazaar|lakh|lakhs|lac|"
        r"crore|crores|cr)?",
        value,
    )

    if not match:
        raise ValueError("Invalid amount")

    number = float(match.group(1))
    unit = match.group(2)

    multipliers = {
        None: 1,
        "k": 1000,
        "thousand": 1000,
        "hazar": 1000,
        "hazaar": 1000,
        "lakh": 100000,
        "lakhs": 100000,
        "lac": 100000,
        "crore": 10000000,
        "crores": 10000000,
        "cr": 10000000,
    }

    amount = number * multipliers[unit]

    if not math.isfinite(amount):
        raise ValueError("Invalid amount")

    return amount


def parse_answer(field: str, text: str) -> Any:
    """Parse and validate a founder's answer."""

    question = get_question(field)

    if question is None:
        raise ValueError("Unsupported question")

    answer = text.strip().casefold()

    if not answer:
        raise ValueError("Answer cannot be empty")

    if question.kind == "boolean":
        if answer not in YES_NO:
            raise ValueError("Please select Haan or Nahi")

        value = YES_NO[answer]

    elif question.kind == "choice":
        options = question.options or {}

        if answer in options:
            value = options[answer]

        elif answer in options.values():
            value = answer

        else:
            raise ValueError("Invalid option")

    elif question.kind == "integer":
        if not re.fullmatch(r"[0-9]{1,3}", answer):
            raise ValueError("Please enter a whole number")

        value = int(answer)

        if field == "age" and value > 120:
            raise ValueError("Invalid age")

    elif question.kind == "amount":
        value = parse_amount(answer)

    elif question.kind == "text":
        value = text.strip()

        if len(value) > 100:
            raise ValueError("Answer is too long")

    else:
        raise ValueError("Unsupported question type")

    # Validate using the existing knowledge-base model.
    try:
        profile = FounderProfile(**{field: value})

    except ValidationError as exc:
        raise ValueError("Invalid answer") from exc

    return getattr(profile, field)


def get_invalid_answer_reply(field: str) -> str:
    """Return a friendly retry message."""

    question = get_question(field)

    if question is None:
        return "Kripya dobara try karein."

    return (
        "Maaf kijiye, jawab samajh nahi aaya. "
        "Kripya sahi jaankari dein.\n\n"
        + question.prompt
    )
