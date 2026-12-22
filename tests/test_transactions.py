
from unittest.mock import patch, MagicMock
from packages.db.ledger.transactions import add_transaction


@patch("packages.db.ledger.transactions.get_connection")
def test_add_transaction(mock_connection):
    conn = MagicMock()
    cur = MagicMock()

    mock_connection.return_value.__enter__.return_value = conn
    conn.cursor.return_value.__enter__.return_value = cur

    cur.fetchone.side_effect = [
        ("business-123",),
        ("transaction-123", "business-123", "income", 1500,
         5, "Product sales", None, "pending")
    ]

    result = add_transaction(
        business_id="business-123",
        founder_id="founder-123",
        data={
            "transaction_type": "income",
            "amount": 1500,
            "quantity": 5,
            "description": "Product sales"
        }
    )

    assert result[0] == "transaction-123"
    assert result[2] == "income"


@patch("packages.db.ledger.transactions.get_connection")
def test_add_transaction_rejects_wrong_business(mock_connection):
    conn = MagicMock()
    cur = MagicMock()

    mock_connection.return_value.__enter__.return_value = conn
    conn.cursor.return_value.__enter__.return_value = cur

    cur.fetchone.return_value = None

    import pytest

    with pytest.raises(ValueError, match="access denied"):
        add_transaction(
            business_id="business-123",
            founder_id="wrong-founder",
            data={
                "transaction_type": "income",
                "amount": 1500
            }
        )
