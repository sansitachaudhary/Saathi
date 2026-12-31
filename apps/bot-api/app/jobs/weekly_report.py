"""Send the weekly report. Run from apps/bot-api on a schedule, for example Sunday evening:

    PYTHONPATH=.:../.. python -m app.jobs.weekly_report 919999999999 [more numbers]

WhatsApp delivers a free-form message only within 24 hours of her last message. Founders
who have been quiet longer need an approved WhatsApp template, which does not exist yet.
"""
import asyncio
import logging
import sys

from app.schemas.messages import IncomingMessage
from app.services import interfaces as ai
from app.services.router import _reply

log = logging.getLogger("saathi.weekly")


async def send_reports(wa_ids: list[str]) -> int:
    """Returns how many failed. One founder's failure does not stop the rest."""
    failed = 0
    for wa_id in wa_ids:
        try:
            report = await ai.weekly_report(wa_id)
            await _reply(IncomingMessage(wa_id=wa_id, message_id="weekly", type="other"), report)
        except Exception:
            failed += 1
            log.exception("Weekly report failed")
    return failed


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(1 if asyncio.run(send_reports(sys.argv[1:])) else 0)
