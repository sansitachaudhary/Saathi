
import pytest
from packages.db.ledger.validators import validate_transaction


def test_valid_transaction():
    data = {
        "transaction_type": "income",
        "amount": 1500,
        "quantity": 5,
        "description": "Sold 5 products",
        "transaction_date": "2026-12-22"
    }

    result = validate_transaction(data)

    assert result["transaction_type"] == "income"
    assert result["amount"] == 1500


def test_invalid_transaction_type():
    data = {
        "transaction_type": "profit",
        "amount": 1500
    }

    with pytest.raises(ValueError):
        validate_transaction(data)


def test_negative_amount():
    data = {
        "transaction_type": "expense",
        "amount": -500
    }

    with pytest.raises(ValueError):
        validate_transaction(data)
