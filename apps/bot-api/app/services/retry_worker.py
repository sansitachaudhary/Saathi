import asyncio
import logging

from app.whatsapp.parser import parse_webhook
from app.services.router import handle_message

from packages.db.whatsapp_inbox import (
    get_retryable_messages,
    claim_message,
    mark_processed,
    mark_failed,
)

log = logging.getLogger("saathi.retry_worker")

MAX_ATTEMPTS = 5
POLL_INTERVAL = 30


async def retry_failed_messages():
    """Retry failed WhatsApp messages from the persistent inbox."""

    messages = get_retryable_messages()

    for item in messages:
        message_id = item["message_id"]

        try:
            claimed = claim_message(
                message_id,
                item["wa_id"],
                item["payload"],
            )

            if not claimed:
                continue

            parsed = parse_webhook(item["payload"])

            msg = next(
                (m for m in parsed if m.message_id == message_id),
                None,
            )

            if msg is None:
                raise ValueError("Stored WhatsApp message could not be parsed")

            await handle_message(msg, raise_errors=True)
            mark_processed(message_id)

        except Exception as exc:
            log.exception("Retry failed for message %s", message_id)

            try:
                mark_failed(message_id, str(exc))
            except Exception:
                log.exception("Could not update retry status for %s", message_id)


async def retry_worker_loop():
    """Poll the inbox continuously for failed messages."""

    while True:
        try:
            await retry_failed_messages()
        except Exception:
            log.exception("Retry worker encountered an error")

        await asyncio.sleep(POLL_INTERVAL)