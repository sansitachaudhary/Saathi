
import pytest

import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "apps" / "bot-api")
)

from app.services.interfaces import Transaction, add_transaction


@pytest.mark.anyio
async def test_live_transaction_adapter():
    tx = Transaction(
        founder_id="9999999999",
        type="sale",
        item="Adapter integration test",
        quantity=2,
        unit_price=150,
        confidence=0.95,
    )

    result = await add_transaction(tx)

    assert result is not None
    assert result[2] == "income"
    assert float(result[3]) == 300.0
    assert result[7] == "pending"
