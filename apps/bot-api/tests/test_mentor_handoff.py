
from uuid import uuid4
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from app.services import mentor_handoff as service


def make_request(**overrides):
    data = {
        "founder_id": uuid4(),
        "founder_first_name": "Test Founder",
        "business": "Papad making",
        "location": "Uttar Pradesh",
        "need": "Help with business registration",
        "consent_given": True,
        "ledger_consent": False,
        "ledger_highlights": [],
    }

    data.update(overrides)

    return service.HandoffRequest(**data)


@pytest.fixture
def mock_db(monkeypatch):
    connection = MagicMock()
    cursor = MagicMock()

    connection.__enter__.return_value = connection
    connection.cursor.return_value = cursor
    cursor.__enter__.return_value = cursor

    monkeypatch.setattr(
        service,
        "get_connection",
        lambda: connection,
    )

    return cursor


def test_valid_handoff():
    request = make_request()
    assert request.consent_given is True


def test_missing_consent_rejected():
    with pytest.raises(ValidationError):
        make_request(consent_given=False)


def test_string_consent_rejected():
    with pytest.raises(ValidationError):
        make_request(consent_given="yes")


def test_ledger_requires_consent():
    with pytest.raises(ValidationError):
        make_request(
            ledger_highlights=["Weekly sales recorded"]
        )


def test_ledger_allowed_with_consent():
    request = make_request(
        ledger_consent=True,
        ledger_highlights=["Weekly sales recorded"],
    )

    assert request.ledger_consent is True
    assert len(request.ledger_highlights) == 1


def test_multiple_ledger_highlights_rejected():
    with pytest.raises(ValidationError):
        make_request(
            ledger_consent=True,
            ledger_highlights=["Sales", "Expenses"],
        )


def test_invalid_founder_id():
    with pytest.raises(ValidationError):
        make_request(founder_id="invalid")


def test_empty_business():
    with pytest.raises(ValidationError):
        make_request(business="")


def test_empty_need():
    with pytest.raises(ValidationError):
        make_request(need="")


def test_empty_location():
    with pytest.raises(ValidationError):
        make_request(location="")


def test_create_handoff(mock_db):
    handoff_id = uuid4()
    mock_db.fetchone.return_value = (handoff_id,)

    result = service.create_handoff(make_request())

    assert result == str(handoff_id)
    mock_db.execute.assert_called_once()


def test_failed_creation(mock_db):
    mock_db.fetchone.return_value = None

    with pytest.raises(RuntimeError):
        service.create_handoff(make_request())


def test_database_error(mock_db):
    mock_db.execute.side_effect = RuntimeError(
        "Database unavailable"
    )

    with pytest.raises(RuntimeError):
        service.create_handoff(make_request())


def test_withdraw_handoff(mock_db):
    handoff_id = uuid4()
    founder_id = uuid4()

    mock_db.fetchone.return_value = (handoff_id,)

    assert service.withdraw_handoff(
        handoff_id,
        founder_id,
    ) is True

    parameters = mock_db.execute.call_args.args[1]

    assert parameters == (handoff_id, founder_id)


def test_withdraw_unknown_handoff(mock_db):
    mock_db.fetchone.return_value = None

    assert service.withdraw_handoff(
        uuid4(),
        uuid4(),
    ) is False
