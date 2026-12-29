
"""Tests for Saathi's eligibility assessment service."""

from datetime import date

import pytest

from schemes_kb import (
    FounderProfile,
    Scheme,
    SchemeSource,
)

from app.services import scheme_assessment as assessment


def mock_scheme(scheme_id, status="verified"):
    """Create synthetic scheme data for tests only."""

    return Scheme(
        id=scheme_id,
        name=f"Test {scheme_id.upper()}",
        category="test",
        summary_simple="Synthetic test scheme.",
        source=SchemeSource(
            url="https://example.invalid",
            accessed_on=date.today(),
            verified_by="Test fixture",
            proof_file="synthetic-test.pdf",
        ),
        status=status,
        last_reviewed=date.today(),
    )


@pytest.fixture
def verified_schemes(monkeypatch):
    schemes = [
        mock_scheme("udyam"),
        mock_scheme("mudra"),
        mock_scheme("pmegp"),
        mock_scheme("gst"),
        mock_scheme("fssai"),
    ]

    monkeypatch.setattr(
        assessment,
        "load_schemes",
        lambda include_drafts=False: schemes,
    )

    return schemes


def test_build_profile():
    profile = assessment.build_profile({
        "scheme_id": "udyam",
        "business_type": "manufacturing",
        "investment_amount": 500000,
    })

    assert profile.business_type == "manufacturing"
    assert profile.investment_amount == 500000
    assert "scheme_id" not in profile.model_dump()


def test_unavailable_scheme(monkeypatch):
    monkeypatch.setattr(
        assessment,
        "load_schemes",
        lambda include_drafts=False: [],
    )

    result = assessment.assess_scheme(
        "udyam",
        FounderProfile(),
    )

    assert result.status == "unavailable"
    assert result.question is None


def test_draft_scheme_blocked(monkeypatch):
    monkeypatch.setattr(
        assessment,
        "load_schemes",
        lambda include_drafts=False: [
            mock_scheme("udyam", status="draft")
        ],
    )

    result = assessment.assess_scheme(
        "udyam",
        FounderProfile(),
    )

    assert result.status == "unavailable"


def test_udyam_first_question(verified_schemes):
    result = assessment.assess_scheme(
        "udyam",
        FounderProfile(),
    )

    assert result.status == "ask_question"
    assert result.question.field == "investment_amount"


def test_udyam_second_question(verified_schemes):
    result = assessment.assess_scheme(
        "udyam",
        FounderProfile(
            investment_amount=500000
        ),
    )

    assert result.status == "ask_question"
    assert result.question.field == "annual_turnover"


def test_udyam_complete(verified_schemes):
    result = assessment.assess_scheme(
        "udyam",
        FounderProfile(
            investment_amount=500000,
            annual_turnover=1000000,
        ),
    )

    assert result.status == "potential_match"
    assert result.question is None
    assert "Micro" in result.reply
    assert "preliminary" in result.reply.lower()


def test_udyam_not_eligible(verified_schemes):
    result = assessment.assess_scheme(
        "udyam",
        FounderProfile(
            investment_amount=2000000000,
            annual_turnover=6000000000,
        ),
    )

    assert result.status == "not_eligible"
    assert result.question is None


def test_pmegp_age_requirement(verified_schemes):
    result = assessment.assess_scheme(
        "pmegp",
        FounderProfile(age=17),
    )

    assert result.status == "not_eligible"
    assert result.question is None


def test_pmegp_conditional_education(verified_schemes):
    result = assessment.assess_scheme(
        "pmegp",
        FounderProfile(
            age=32,
            is_new_business=True,
            has_received_subsidy=False,
            business_type="manufacturing",
            project_cost=1500000,
        ),
    )

    assert result.status == "ask_question"
    assert result.question.field == "education_level"


def test_pmegp_unsupported_classification(verified_schemes):
    result = assessment.assess_scheme(
        "pmegp",
        FounderProfile(
            age=32,
            is_new_business=True,
            has_received_subsidy=False,
            business_type="trading",
            project_cost=500000,
        ),
    )

    assert result.status == "manual_review"
    assert result.question is None


def test_mudra_conditional_question(verified_schemes):
    result = assessment.assess_scheme(
        "mudra",
        FounderProfile(
            loan_amount=1500000,
            business_type="manufacturing",
            business_structure="sole_proprietorship",
        ),
    )

    assert result.status == "ask_question"
    assert result.question.field == "has_repaid_tarun"


def test_mudra_manual_review(verified_schemes):
    result = assessment.assess_scheme(
        "mudra",
        FounderProfile(
            loan_amount=500000,
            business_type="manufacturing",
            business_structure="sole_proprietorship",
        ),
    )

    assert result.status == "manual_review"
    assert result.question is None


def test_gst_manual_review(verified_schemes):
    result = assessment.assess_scheme(
        "gst",
        FounderProfile(
            annual_turnover=1000000,
            state="Delhi",
            supply_type="goods",
            has_gst=False,
        ),
    )

    assert result.status == "manual_review"


def test_fssai_first_question(verified_schemes):
    result = assessment.assess_scheme(
        "fssai",
        FounderProfile(),
    )

    assert result.status == "ask_question"
    assert result.question.field == "is_food_business"


def test_fssai_non_food_business(verified_schemes):
    result = assessment.assess_scheme(
        "fssai",
        FounderProfile(
            is_food_business=False
        ),
    )

    assert result.status == "not_eligible"
    assert result.question is None
