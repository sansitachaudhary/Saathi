
"""Tests for the dynamic eligibility questionnaire."""

import pytest

from schemes_kb import FounderProfile

from app.services.scheme_questions import (
    get_question,
    get_next_question,
    parse_amount,
    parse_answer,
    get_invalid_answer_reply,
)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("500000", 500000),
        ("5 lakh", 500000),
        ("2.5 crore", 25000000),
        ("50k", 50000),
        ("1,50,000", 150000),
        ("Rs. 5000", 5000),
        ("₹5000", 5000),
        ("10 hazaar", 10000),
        ("0", 0),
    ],
)
def test_parse_amount(text, expected):
    assert parse_amount(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "-500",
        "hello",
        "",
        "NaN",
        "infinity",
        "5 million",
    ],
)
def test_invalid_amount(text):
    with pytest.raises(ValueError):
        parse_amount(text)


def test_age_answer():
    assert parse_answer("age", "32") == 32


def test_invalid_age():
    with pytest.raises(ValueError):
        parse_answer("age", "150")


def test_boolean_yes():
    assert parse_answer("has_gst", "haan") is True


def test_boolean_no():
    assert parse_answer("has_gst", "nahi") is False


def test_invalid_boolean():
    with pytest.raises(ValueError):
        parse_answer("has_gst", "maybe")


def test_business_type():
    assert (
        parse_answer("business_type", "1")
        == "manufacturing"
    )


def test_invalid_business_type():
    with pytest.raises(ValueError):
        parse_answer("business_type", "9")


def test_loan_amount():
    assert (
        parse_answer("loan_amount", "5 lakh")
        == 500000
    )


def test_zero_loan_amount():
    with pytest.raises(ValueError):
        parse_answer("loan_amount", "0")


def test_supply_type():
    assert parse_answer("supply_type", "3") == "both"


def test_state_answer():
    assert parse_answer("state", "Delhi") == "Delhi"


def test_get_question():
    question = get_question("annual_turnover")

    assert question is not None
    assert question.kind == "amount"


def test_unknown_question():
    assert get_question("unknown_field") is None


def test_next_question():
    profile = FounderProfile()

    question = get_next_question(
        ["investment_amount", "annual_turnover"],
        profile,
    )

    assert question.field == "investment_amount"


def test_skip_answered_question():
    profile = FounderProfile(
        investment_amount=500000
    )

    question = get_next_question(
        ["investment_amount", "annual_turnover"],
        profile,
    )

    assert question.field == "annual_turnover"


def test_all_questions_answered():
    profile = FounderProfile(
        investment_amount=500000,
        annual_turnover=1000000,
    )

    question = get_next_question(
        ["investment_amount", "annual_turnover"],
        profile,
    )

    assert question is None


def test_skip_unsupported_field():
    question = get_next_question(
        ["unknown_field", "age"],
        FounderProfile(),
    )

    assert question.field == "age"


def test_false_is_already_answered():
    profile = FounderProfile(has_gst=False)

    question = get_next_question(
        ["has_gst"],
        profile,
    )

    assert question is None


def test_retry_message():
    reply = get_invalid_answer_reply("age")

    assert "dobara" in reply or "Kripya" in reply
    assert "umar" in reply
