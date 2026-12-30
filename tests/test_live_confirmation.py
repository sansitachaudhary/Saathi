
import pytest

from packages.db.ledger.transactions import (
    add_transaction,
    confirm_transaction,
    reject_transaction,
    get_transaction,
)

FOUNDER_ID = "ef7a9c2b-7045-448f-93c8-3a23616bf4fe"
BUSINESS_ID = "06618f9c-7ddc-4b46-9865-409e70e967d9"


def test_live_transaction_confirmation():
    data = {
        "transaction_type": "income",
        "amount": 123,
        "quantity": 1,
        "description": "Confirmation integration test",
    }

    created = add_transaction(
        business_id=BUSINESS_ID,
        founder_id=FOUNDER_ID,
        data=data,
    )

    transaction_id = created[0]

    assert created[7] == "pending"

    confirmed = confirm_transaction(
        transaction_id=transaction_id,
        business_id=BUSINESS_ID,
        founder_id=FOUNDER_ID,
    )

    assert confirmed[7] == "confirmed"

    saved = get_transaction(
        transaction_id=transaction_id,
        business_id=BUSINESS_ID,
        founder_id=FOUNDER_ID,
    )

    assert saved[7] == "confirmed"


def test_live_transaction_rejection():
    data = {
        "transaction_type": "expense",
        "amount": 50,
        "quantity": 1,
        "description": "Rejection integration test",
    }

    created = add_transaction(
        business_id=BUSINESS_ID,
        founder_id=FOUNDER_ID,
        data=data,
    )

    transaction_id = created[0]

    assert created[7] == "pending"

    rejected = reject_transaction(
        transaction_id=transaction_id,
        business_id=BUSINESS_ID,
        founder_id=FOUNDER_ID,
    )

    assert rejected[7] == "rejected"
