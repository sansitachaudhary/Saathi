
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.services import founder_lookup as service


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


def make_row():
    return (
        uuid4(),
        "Test Founder",
        uuid4(),
        "Papad making",
        "Uttar Pradesh",
    )


def test_normalize_phone():
    assert service.normalize_phone(
        "919999999999"
    ) == "919999999999"


def test_normalize_plus_phone():
    assert service.normalize_phone(
        "+919999999999"
    ) == "919999999999"


@pytest.mark.parametrize(
    "phone",
    [
        "",
        "abc",
        "123",
        "1234567890123456",
        "91abc123456",
    ],
)
def test_invalid_phone(phone):
    with pytest.raises(ValueError):
        service.normalize_phone(phone)


def test_lookup_founder(mock_db):

    row = make_row()

    mock_db.fetchall.return_value = [row]

    founder = service.lookup_founder(
        "919999999999"
    )

    assert founder is not None
    assert founder.founder_id == row[0]
    assert founder.first_name == "Test"
    assert founder.business_id == row[2]
    assert founder.business_name == "Papad making"
    assert founder.location == "Uttar Pradesh"


def test_founder_not_found(mock_db):

    mock_db.fetchall.return_value = []

    assert service.lookup_founder(
        "919999999999"
    ) is None


def test_multiple_matches(mock_db):

    mock_db.fetchall.return_value = [
        make_row(),
        make_row(),
    ]

    assert service.lookup_founder(
        "919999999999"
    ) is None


def test_missing_name(mock_db):

    row = list(make_row())
    row[1] = None

    mock_db.fetchall.return_value = [tuple(row)]

    assert service.lookup_founder(
        "919999999999"
    ) is None


def test_missing_business(mock_db):

    row = list(make_row())
    row[3] = ""

    mock_db.fetchall.return_value = [tuple(row)]

    assert service.lookup_founder(
        "919999999999"
    ) is None


def test_missing_location(mock_db):

    row = list(make_row())
    row[4] = None

    mock_db.fetchall.return_value = [tuple(row)]

    assert service.lookup_founder(
        "919999999999"
    ) is None


def test_parameterized_query(mock_db):

    mock_db.fetchall.return_value = []

    service.lookup_founder("919999999999")

    parameters = mock_db.execute.call_args.args[1]

    assert parameters == (
        "919999999999",
        "+919999999999",
    )


def test_phone_not_in_returned_profile(mock_db):

    mock_db.fetchall.return_value = [make_row()]

    founder = service.lookup_founder(
        "919999999999"
    )

    assert not hasattr(founder, "phone_number")


def test_database_error(mock_db):

    mock_db.execute.side_effect = RuntimeError(
        "Database unavailable"
    )

    with pytest.raises(RuntimeError):
        service.lookup_founder("919999999999")
