
from typing import Literal

from pydantic import BaseModel, Field

from .models import FounderProfile, Scheme
from .loader import load_schemes


class EligibilityResult(BaseModel):
    scheme: Scheme

    status: Literal[
        "potential_match",
        "not_eligible",
        "needs_information"
    ]

    reasons: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)


def check_pmegp(
    profile: FounderProfile,
    scheme: Scheme,
) -> EligibilityResult:

    reasons = []
    missing = []

    # Age requirement
    if profile.age is None:
        missing.append("age")
    elif profile.age <= 18:
        reasons.append(
            "Applicant must be above 18 years of age."
        )

    # New business requirement
    if profile.is_new_business is None:
        missing.append("is_new_business")
    elif not profile.is_new_business:
        reasons.append(
            "This PMEGP component is for new enterprises."
        )

    # Previous subsidy requirement
    if profile.has_received_subsidy is None:
        missing.append("has_received_subsidy")
    elif profile.has_received_subsidy:
        reasons.append(
            "Previous government subsidy may exclude "
            "the enterprise from this component."
        )

    # Business type and project cost
    if profile.business_type is None:
        missing.append("business_type")

    if profile.project_cost is None:
        missing.append("project_cost")

    if (
        profile.business_type is not None
        and profile.project_cost is not None
    ):
        business_type = (
            profile.business_type.strip().lower()
        )

        education_required = False

        if business_type == "manufacturing":
            education_required = (
                profile.project_cost > 1000000
            )

        elif business_type in (
            "service", "business"
        ):
            education_required = (
                profile.project_cost > 500000
            )

        else:
            missing.append(
                "business_type_classification"
            )

        if education_required:
            if profile.education_level is None:
                missing.append("education_level")

            elif profile.education_level < 8:
                reasons.append(
                    "Class VIII qualification is required "
                    "for this project cost."
                )

    if reasons:
        status = "not_eligible"

    elif missing:
        status = "needs_information"

    else:
        status = "potential_match"
        reasons.append(
            "Preliminary requirements are satisfied. "
            "Additional official checks are required."
        )

    return EligibilityResult(
        scheme=scheme,
        status=status,
        reasons=reasons,
        missing_fields=missing,
    )



def check_udyam(
    profile: FounderProfile,
    scheme: Scheme,
) -> EligibilityResult:

    missing = []

    if profile.investment_amount is None:
        missing.append("investment_amount")

    if profile.annual_turnover is None:
        missing.append("annual_turnover")

    if missing:
        return EligibilityResult(
            scheme=scheme,
            status="needs_information",
            missing_fields=missing,
        )

    investment = profile.investment_amount
    turnover = profile.annual_turnover

    if investment <= 25000000 and turnover <= 100000000:
        category = "Micro"

    elif investment <= 250000000 and turnover <= 1000000000:
        category = "Small"

    elif investment <= 1250000000 and turnover <= 5000000000:
        category = "Medium"

    else:
        return EligibilityResult(
            scheme=scheme,
            status="not_eligible",
            reasons=[
                "Reported amounts exceed the MSME limits."
            ],
        )

    return EligibilityResult(
        scheme=scheme,
        status="potential_match",
        reasons=[
            f"Preliminary MSME classification: {category}.",
            "Official classification and registration checks are required."
        ],
    )


def check_mudra(
    profile: FounderProfile,
    scheme: Scheme,
) -> EligibilityResult:

    missing = []

    if profile.loan_amount is None:
        missing.append("loan_amount")

    if profile.business_type is None:
        missing.append("business_type")

    if profile.business_structure is None:
        missing.append("business_structure")

    if missing:
        return EligibilityResult(
            scheme=scheme,
            status="needs_information",
            missing_fields=missing,
        )

    amount = profile.loan_amount

    if amount <= 50000:
        category = "Shishu"

    elif amount <= 500000:
        category = "Kishor"

    elif amount <= 1000000:
        category = "Tarun"

    elif amount <= 2000000:
        category = "Tarun Plus"

        if profile.has_repaid_tarun is None:
            return EligibilityResult(
                scheme=scheme,
                status="needs_information",
                missing_fields=["has_repaid_tarun"],
            )

        if not profile.has_repaid_tarun:
            return EligibilityResult(
                scheme=scheme,
                status="not_eligible",
                reasons=[
                    "Tarun Plus requires successful repayment "
                    "of a previous Tarun loan."
                ],
            )

    else:
        return EligibilityResult(
            scheme=scheme,
            status="not_eligible",
            reasons=[
                "Requested amount exceeds the PMMY loan limit."
            ],
        )

    return EligibilityResult(
        scheme=scheme,
        status="needs_information",
        reasons=[
            f"Indicative loan category: {category}.",
            "Business eligibility and lender requirements "
            "must be confirmed."
        ],
    )


def check_gst(
    profile: FounderProfile,
    scheme: Scheme,
) -> EligibilityResult:

    missing = []

    if profile.annual_turnover is None:
        missing.append("annual_turnover")

    if profile.state is None:
        missing.append("state")

    if profile.supply_type is None:
        missing.append("supply_type")

    if profile.has_gst is None:
        missing.append("has_gst")

    if missing:
        return EligibilityResult(
            scheme=scheme,
            status="needs_information",
            missing_fields=missing,
        )

    if profile.has_gst:
        message = "Founder reports an existing GST registration."

    else:
        message = (
            "GST registration requirements need assessment "
            "based on turnover, state and business activities."
        )

    return EligibilityResult(
        scheme=scheme,
        status="needs_information",
        reasons=[
            message,
            "Current thresholds, compulsory registration "
            "rules and exemptions require official review."
        ],
    )


def check_fssai(
    profile: FounderProfile,
    scheme: Scheme,
) -> EligibilityResult:

    if profile.is_food_business is None:
        return EligibilityResult(
            scheme=scheme,
            status="needs_information",
            missing_fields=["is_food_business"],
        )

    if not profile.is_food_business:
        return EligibilityResult(
            scheme=scheme,
            status="not_eligible",
            reasons=[
                "FSSAI registration and licensing apply "
                "to food business activities."
            ],
        )

    if profile.annual_turnover is None:
        return EligibilityResult(
            scheme=scheme,
            status="needs_information",
            missing_fields=["annual_turnover"],
        )

    turnover = profile.annual_turnover

    if turnover <= 15000000:
        category = "Registration"

    elif turnover <= 500000000:
        category = "State Licence"

    else:
        category = "Central Licence"

    return EligibilityResult(
        scheme=scheme,
        status="potential_match",
        reasons=[
            f"Indicative turnover-based category: {category}.",
            *([
                "Caterers and grain, cereal or pulse mills need "
                "at least a State Licence at any turnover."
            ] if category == "Registration" else []),
            *([
                "E-commerce, importers, exporters, proprietary foods "
                "and health supplements need a Central Licence "
                "at any turnover."
            ] if category != "Central Licence" else []),
            "Check your kind of business in the eligibility "
            "table on foscos.fssai.gov.in.",
        ],
    )


def check_eligibility(
    profile: FounderProfile,
    scheme: Scheme,
) -> EligibilityResult:

    handlers = {
        "pmegp": check_pmegp,
        "udyam": check_udyam,
        "mudra": check_mudra,
        "gst": check_gst,
        "fssai": check_fssai,
    }

    handler = handlers.get(scheme.id)

    if handler is not None:
        return handler(profile, scheme)

    return EligibilityResult(
        scheme=scheme,
        status="needs_information",
        reasons=[
            "Eligibility rules are not implemented yet."
        ],
    )


def match_schemes(
    profile: FounderProfile,
    include_drafts: bool = False,
) -> list[EligibilityResult]:

    results = []

    for scheme in load_schemes(
        include_drafts=include_drafts
    ):
        result = check_eligibility(profile, scheme)

        if result.status != "not_eligible":
            results.append(result)

    return results
