
import pytest

from schemes_kb import (
    FounderProfile,
    get_scheme,
    check_eligibility,
    match_schemes,
)


def evaluate(scheme_id, **kwargs):
    profile = FounderProfile(**kwargs)
    scheme = get_scheme(
        scheme_id,
        include_drafts=True,
    )
    return check_eligibility(profile, scheme)


# PMEGP TESTS

def test_pmegp_potential_match():
    result = evaluate(
        "pmegp",
        age=32,
        business_type="manufacturing",
        is_new_business=True,
        has_received_subsidy=False,
        project_cost=500000,
        education_level=12,
    )

    assert result.status == "potential_match"


def test_pmegp_underage():
    result = evaluate("pmegp", age=17)

    assert result.status == "not_eligible"


def test_pmegp_missing_information():
    result = evaluate("pmegp", age=25)

    assert result.status == "needs_information"
    assert "project_cost" in result.missing_fields


def test_pmegp_education_requirement():
    result = evaluate(
        "pmegp",
        age=30,
        business_type="manufacturing",
        is_new_business=True,
        has_received_subsidy=False,
        project_cost=1500000,
        education_level=7,
    )

    assert result.status == "not_eligible"


# UDYAM TESTS

@pytest.mark.parametrize(
    "investment,turnover,category",
    [
        (200000, 800000, "Micro"),
        (25000000, 100000000, "Micro"),
        (30000000, 200000000, "Small"),
        (300000000, 2000000000, "Medium"),
    ],
)
def test_udyam_classification(
    investment, turnover, category
):
    result = evaluate(
        "udyam",
        investment_amount=investment,
        annual_turnover=turnover,
    )

    assert result.status == "potential_match"
    assert category in result.reasons[0]


def test_udyam_above_limit():
    result = evaluate(
        "udyam",
        investment_amount=1300000000,
        annual_turnover=6000000000,
    )

    assert result.status == "not_eligible"


def test_udyam_missing_information():
    result = evaluate("udyam")

    assert result.status == "needs_information"
    assert "annual_turnover" in result.missing_fields


# MUDRA TESTS

@pytest.mark.parametrize(
    "amount,category",
    [
        (50000, "Shishu"),
        (300000, "Kishor"),
        (1000000, "Tarun"),
        (1500000, "Tarun Plus"),
    ],
)
def test_mudra_loan_category(amount, category):
    result = evaluate(
        "mudra",
        loan_amount=amount,
        business_type="manufacturing",
        business_structure="proprietorship",
        has_repaid_tarun=True,
    )

    assert result.status == "needs_information"
    assert category in result.reasons[0]


def test_mudra_tarun_plus_without_repayment():
    result = evaluate(
        "mudra",
        loan_amount=1500000,
        business_type="manufacturing",
        business_structure="proprietorship",
        has_repaid_tarun=False,
    )

    assert result.status == "not_eligible"


def test_mudra_above_limit():
    result = evaluate(
        "mudra",
        loan_amount=2500000,
        business_type="manufacturing",
        business_structure="proprietorship",
    )

    assert result.status == "not_eligible"


# GST TESTS

def test_gst_missing_information():
    result = evaluate("gst")

    assert result.status == "needs_information"
    assert "state" in result.missing_fields


def test_gst_requires_official_review():
    result = evaluate(
        "gst",
        state="Uttar Pradesh",
        annual_turnover=800000,
        supply_type="goods",
        has_gst=False,
    )

    assert result.status == "needs_information"


# FSSAI TESTS

@pytest.mark.parametrize(
    "turnover,category",
    [
        (800000, "Registration"),
        (15000000, "Registration"),
        (20000000, "State Licence"),
        (500000000, "State Licence"),
        (600000000, "Central Licence"),
    ],
)
def test_fssai_category(turnover, category):
    result = evaluate(
        "fssai",
        is_food_business=True,
        annual_turnover=turnover,
    )

    assert result.status == "potential_match"
    assert category in result.reasons[0]


def test_fssai_warns_about_kinds_that_need_a_licence_at_any_turnover():
    result = evaluate(
        "fssai",
        is_food_business=True,
        annual_turnover=800000,
    )

    reasons = " ".join(result.reasons)
    assert "Caterers" in reasons
    assert "E-commerce" in reasons


def test_fssai_non_food_business():
    result = evaluate(
        "fssai",
        is_food_business=False,
    )

    assert result.status == "not_eligible"


def test_fssai_missing_information():
    result = evaluate("fssai")

    assert result.status == "needs_information"
    assert "is_food_business" in result.missing_fields


# INTEGRATION TESTS

def test_all_five_schemes():
    results = match_schemes(
        FounderProfile(),
        include_drafts=True,
    )

    assert len(results) == 5


def test_drafts_excluded_by_default():
    results = match_schemes(FounderProfile())

    assert all(
        result.scheme.status == "verified"
        for result in results
    )
