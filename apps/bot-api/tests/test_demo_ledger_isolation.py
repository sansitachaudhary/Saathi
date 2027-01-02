import pytest

from app.services import demo_ledger


A = "demo:visitor-a"
B = "demo:visitor-b"


@pytest.fixture(autouse=True)
def cleanup():

    demo_ledger.discard(A)
    demo_ledger.discard(B)

    yield

    demo_ledger.discard(A)
    demo_ledger.discard(B)


def test_independent_ledgers():

    demo_ledger.add(
        A,
        {
            "transaction_type": "income",
            "amount": 500,
        },
    )

    assert len(demo_ledger.read(A, "pending")) == 1
    assert demo_ledger.read(B, "pending") == []


def test_cross_session_confirmation_blocked():

    row = demo_ledger.add(
        A,
        {
            "transaction_type": "income",
            "amount": 500,
        },
    )

    with pytest.raises(ValueError):

        demo_ledger.finish(
            B,
            A,
            row[0],
            "confirmed",
        )

    assert len(
        demo_ledger.read(A, "pending")
    ) == 1


def test_transaction_confirmed_once():

    row = demo_ledger.add(
        A,
        {
            "transaction_type": "income",
            "amount": 500,
        },
    )

    demo_ledger.finish(
        A,
        A,
        row[0],
        "confirmed",
    )

    assert len(
        demo_ledger.read(A, "confirmed")
    ) == 1

    with pytest.raises(ValueError):

        demo_ledger.finish(
            A,
            A,
            row[0],
            "confirmed",
        )


def test_session_expiry(monkeypatch):

    monkeypatch.setattr(
        demo_ledger,
        "monotonic",
        lambda: 10000,
    )

    demo_ledger.add(
        A,
        {
            "transaction_type": "expense",
            "amount": 200,
        },
    )

    monkeypatch.setattr(
        demo_ledger,
        "monotonic",
        lambda: 10000 + demo_ledger.TTL + 1,
    )

    assert demo_ledger.read(A, "pending") == []