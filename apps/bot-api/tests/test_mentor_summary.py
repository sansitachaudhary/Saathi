
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.services.founder_lookup import FounderDetails
from app.services import mentor_summary as service


@pytest.fixture
def founder():
    return FounderDetails(
        founder_id=uuid4(),
        first_name="Test",
        business_id=uuid4(),
        business_name="Papad making",
        location="Uttar Pradesh",
    )


def make_request(founder, **overrides):

    data = {
        "founder": founder,
        "need": "funding",
        "consent_given": True,
        "ledger_consent": False,
    }

    data.update(overrides)

    return service.build_handoff_request(**data)


def test_build_request(founder):

    request = make_request(founder)

    assert request.founder_id == founder.founder_id
    assert request.business == founder.business_name
    assert request.consent_given is True


def test_missing_consent(founder):

    with pytest.raises(ValidationError):
        make_request(
            founder,
            consent_given=False,
        )


def test_invalid_need(founder):

    with pytest.raises(ValueError):
        make_request(
            founder,
            need="invalid",
        )


def test_summary_contains_profile(founder):

    summary = service.format_summary(
        make_request(founder)
    )

    assert "Test" in summary
    assert "Papad making" in summary
    assert "Uttar Pradesh" in summary


def test_summary_without_ledger(founder):

    summary = service.format_summary(
        make_request(founder)
    )

    assert "Ledger:" not in summary


def test_summary_with_ledger(founder):

    request = make_request(
        founder,
        ledger_consent=True,
        ledger_highlights=[
            "Weekly sales recorded"
        ],
    )

    summary = service.format_summary(request)

    assert "Weekly sales recorded" in summary


def test_ledger_without_consent_rejected(founder):

    with pytest.raises(ValidationError):
        make_request(
            founder,
            ledger_highlights=[
                "Weekly sales recorded"
            ],
        )


def test_internal_ids_not_shared(founder):

    summary = service.format_summary(
        make_request(founder)
    )

    assert str(founder.founder_id) not in summary
    assert str(founder.business_id) not in summary


def test_summary_maximum_five_lines(founder):

    request = make_request(
        founder,
        ledger_consent=True,
        ledger_highlights=["Weekly sales recorded"],
    )

    assert len(
        service.format_summary(request).splitlines()
    ) <= 5


def test_approval_message(founder):

    reply = service.build_approval_message(
        make_request(founder)
    )

    assert "approve" in reply
    assert "cancel" in reply


def test_no_false_submission(founder):

    reply = service.build_approval_message(
        make_request(founder)
    )

    assert "abhi submit nahi hui" in reply


@pytest.mark.parametrize(
    "answer, expected",
    [
        ("1", "funding"),
        ("2", "registration"),
        ("3", "marketing"),
        ("4", "business"),
        ("5", "ledger"),
        ("6", "other"),
    ],
)
def test_parse_need_options(answer, expected):

    assert service.parse_need_option(
        answer
    ) == expected


def test_invalid_option():

    with pytest.raises(ValueError):
        service.parse_need_option("9")


def test_need_options():

    reply = service.get_need_options()

    assert "Funding" in reply
    assert "Marketing" in reply
    assert "Business accounts" in reply
