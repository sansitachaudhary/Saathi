
from unittest.mock import patch, MagicMock

import pytest

from packages.db.ledger.transactions import (
    add_transaction,
    confirm_transaction,
    reject_transaction,
)


def create_mock_database(mock_connection):
    conn = MagicMock()
    cur = MagicMock()

    mock_connection.return_value.__enter__.return_value = conn
    conn.cursor.return_value.__enter__.return_value = cur

    return cur


@patch("packages.db.ledger.transactions.get_connection")
def test_add_transaction(mock_connection):
    cur = create_mock_database(mock_connection)

    cur.fetchone.side_effect = [
        ("business-123",),
        (
            "transaction-123",
            "business-123",
            "income",
            1500,
            5,
            "Product sales",
            None,
            "pending",
        ),
    ]

    result = add_transaction(
        business_id="business-123",
        founder_id="founder-123",
        data={
            "transaction_type": "income",
            "amount": 1500,
            "quantity": 5,
            "description": "Product sales",
        },
    )

    assert result[0] == "transaction-123"
    assert result[2] == "income"
    assert result[7] == "pending"


@patch("packages.db.ledger.transactions.get_connection")
def test_add_transaction_rejects_wrong_business(mock_connection):
    cur = create_mock_database(mock_connection)
    cur.fetchone.return_value = None

    with pytest.raises(ValueError, match="access denied"):
        add_transaction(
            business_id="business-123",
            founder_id="wrong-founder",
            data={
                "transaction_type": "income",
                "amount": 1500,
            },
        )


@patch("packages.db.ledger.transactions.get_connection")
def test_confirm_transaction(mock_connection):
    cur = create_mock_database(mock_connection)

    cur.fetchone.side_effect = [
        ("business-123",),
        (
            "transaction-123",
            "business-123",
            "income",
            1500,
            5,
            "Product sales",
            None,
            "confirmed",
        ),
    ]

    result = confirm_transaction(
        transaction_id="transaction-123",
        business_id="business-123",
        founder_id="founder-123",
    )

    assert result[0] == "transaction-123"
    assert result[7] == "confirmed"


@patch("packages.db.ledger.transactions.get_connection")
def test_reject_transaction(mock_connection):
    cur = create_mock_database(mock_connection)

    cur.fetchone.side_effect = [
        ("business-123",),
        (
            "transaction-123",
            "business-123",
            "income",
            1500,
            5,
            "Product sales",
            None,
            "rejected",
        ),
    ]

    result = reject_transaction(
        transaction_id="transaction-123",
        business_id="business-123",
        founder_id="founder-123",
    )

    assert result[0] == "transaction-123"
    assert result[7] == "rejected"


@patch("packages.db.ledger.transactions.get_connection")
def test_confirm_already_processed_transaction(mock_connection):
    cur = create_mock_database(mock_connection)

    cur.fetchone.side_effect = [
        ("business-123",),
        None,
    ]

    with pytest.raises(ValueError, match="already processed"):
        confirm_transaction(
            transaction_id="transaction-123",
            business_id="business-123",
            founder_id="founder-123",
        )


@patch("packages.db.ledger.transactions.get_connection")
def test_reject_wrong_business(mock_connection):
    cur = create_mock_database(mock_connection)
    cur.fetchone.return_value = None

    with pytest.raises(ValueError, match="access denied"):
        reject_transaction(
            transaction_id="transaction-123",
            business_id="business-123",
            founder_id="wrong-founder",
        )


@patch("packages.db.ledger.transactions.get_connection")
def test_get_pending_transactions(mock_connection):
    cur = create_mock_database(mock_connection)

    cur.fetchone.return_value = ("business-123",)

    cur.fetchall.return_value = [
        (
            "transaction-123",
            "business-123",
            "income",
            1500,
            5,
            "Product sales",
            None,
            "pending",
        )
    ]

    from packages.db.ledger.transactions import get_pending_transactions

    result = get_pending_transactions(
        business_id="business-123",
        founder_id="founder-123",
    )

    assert len(result) == 1
    assert result[0][0] == "transaction-123"
    assert result[0][7] == "pending"
