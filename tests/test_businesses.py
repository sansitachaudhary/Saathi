from unittest.mock import MagicMock, patch

from packages.db.ledger.businesses import get_default_business


FOUNDER = ("founder-1", "Test Founder", "919999999999")
BUSINESS = ("business-1", "Test Store", "Retail")
SECOND_BUSINESS = ("business-2", "Test Cafe", "Food")


def mock_database(mock_connection, rows):
    conn = MagicMock()
    cursor = MagicMock()

    mock_connection.return_value.__enter__.return_value = conn
    conn.cursor.return_value.__enter__.return_value = cursor
    cursor.fetchall.return_value = rows

    return cursor


@patch("packages.db.ledger.businesses.get_connection")
def test_founder_not_found(mock_connection):
    mock_database(mock_connection, [])

    result = get_default_business("919999999999")

    assert result["status"] == "not_found"
    assert result["founder"] is None
    assert result["business"] is None


@patch("packages.db.ledger.businesses.get_connection")
def test_founder_without_business(mock_connection):
    mock_database(
        mock_connection,
        [FOUNDER + (None, None, None)],
    )

    result = get_default_business("919999999999")

    assert result["status"] == "no_business"
    assert result["founder"] == FOUNDER
    assert result["business"] is None


@patch("packages.db.ledger.businesses.get_connection")
def test_single_business_selected(mock_connection):
    mock_database(
        mock_connection,
        [FOUNDER + BUSINESS],
    )

    result = get_default_business("919999999999")

    assert result["status"] == "selected"
    assert result["founder"] == FOUNDER
    assert result["business"] == BUSINESS


@patch("packages.db.ledger.businesses.get_connection")
def test_multiple_businesses(mock_connection):
    mock_database(
        mock_connection,
        [
            FOUNDER + BUSINESS,
            FOUNDER + SECOND_BUSINESS,
        ],
    )

    result = get_default_business("919999999999")

    assert result["status"] == "selection_required"
    assert result["businesses"] == [
        BUSINESS,
        SECOND_BUSINESS,
    ]


@patch("packages.db.ledger.businesses.get_connection")
def test_only_one_database_query(mock_connection):
    cursor = mock_database(
        mock_connection,
        [FOUNDER + BUSINESS],
    )

    get_default_business("919999999999")

    mock_connection.assert_called_once()
    cursor.execute.assert_called_once()

    query, params = cursor.execute.call_args.args

    assert "LEFT JOIN" in query
    assert params == ("919999999999",)