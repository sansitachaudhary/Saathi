
import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "apps" / "bot-api")
)

from app.schemas.messages import IncomingMessage
from app.services import router


@pytest.fixture
def message():
    return IncomingMessage(
        message_id="test-message-001",
        wa_id="9999999999",
        type="text",
        text="haan",
    )


@pytest.mark.anyio
async def test_confirm_pending_transaction(message):
    pending_transaction = (
        "transaction-123",
        "business-123",
        "income",
        1500,
        5,
        "Product sales",
        None,
        "pending",
    )

    with (
        patch.object(
            router.ai,
            "get_pending_transactions",
            new=AsyncMock(return_value=[pending_transaction]),
        ) as get_pending,
        patch.object(
            router.ai,
            "confirm_transaction",
            new=AsyncMock(),
        ) as confirm,
        patch.object(
            router,
            "_reply",
            new=AsyncMock(),
        ) as reply,
    ):
        await router._handle_founder_words(
            message,
            "haan",
        )

        get_pending.assert_awaited_once_with("9999999999")

        confirm.assert_awaited_once_with(
            transaction_id="transaction-123",
            business_id="business-123",
            founder_id="9999999999",
        )

        reply.assert_awaited_once()


@pytest.mark.anyio
async def test_reject_pending_transaction(message):
    pending_transaction = (
        "transaction-123",
        "business-123",
        "income",
        1500,
        5,
        "Product sales",
        None,
        "pending",
    )

    with (
        patch.object(
            router.ai,
            "get_pending_transactions",
            new=AsyncMock(return_value=[pending_transaction]),
        ),
        patch.object(
            router.ai,
            "reject_transaction",
            new=AsyncMock(),
        ) as reject,
        patch.object(
            router,
            "_reply",
            new=AsyncMock(),
        ) as reply,
    ):
        await router._handle_founder_words(
            message,
            "nahi",
        )

        reject.assert_awaited_once_with(
            transaction_id="transaction-123",
            business_id="business-123",
            founder_id="9999999999",
        )

        reply.assert_awaited_once()


@pytest.mark.anyio
async def test_confirmation_without_pending_transaction(message):
    with (
        patch.object(
            router.ai,
            "get_pending_transactions",
            new=AsyncMock(return_value=[]),
        ),
        patch.object(
            router,
            "_reply",
            new=AsyncMock(),
        ) as reply,
    ):
        await router._handle_founder_words(
            message,
            "haan",
        )

        reply.assert_awaited_once()


@pytest.mark.anyio
async def test_multiple_pending_transactions(message):
    pending = [
        ("transaction-1", "business-123", "income", 100, 1, "Sale", None, "pending"),
        ("transaction-2", "business-123", "expense", 50, 1, "Expense", None, "pending"),
    ]

    with (
        patch.object(
            router.ai,
            "get_pending_transactions",
            new=AsyncMock(return_value=pending),
        ),
        patch.object(
            router.ai,
            "confirm_transaction",
            new=AsyncMock(),
        ) as confirm,
        patch.object(
            router,
            "_reply",
            new=AsyncMock(),
        ) as reply,
    ):
        await router._handle_founder_words(
            message,
            "haan",
        )

        confirm.assert_not_awaited()
        reply.assert_awaited_once()
