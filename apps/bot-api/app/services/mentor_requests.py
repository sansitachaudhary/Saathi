"""Founder side of saved mentor requests: submit, check status, withdraw, be told of changes."""
import logging
import re
from typing import Optional
from uuid import UUID

from app.config import settings
from app.services.founder_lookup import FounderDetails, lookup_founder
from app.services.interfaces import DEMO_PREFIX, _ledger_phone
from app.services.mentor_assignments import assign_waiting
from app.services.mentor_flow import is_mentor_intent
from app.services.mentor_handoff import HandoffRequest, create_handoff, get_connection, withdraw_handoff
from app.whatsapp.client import send_text

log = logging.getLogger("saathi.mentor")

HOW_TO_FOLLOW_UP = (
    "Status dekhne ke liye \"mentor status\" likhein.\n"
    "Request wapas lene ke liye \"mentor cancel\" likhein."
)

STATUS_TEXT = {
    "pending": "Aapki mentor request bheji ja chuki hai. Mentor ke jawab ka intezaar hai.",
    "accepted": "Aapki mentor request accept ho gayi hai.",
    "declined": "Mentor abhi madad nahi kar paayenge. Dobara request karne ke liye \"mentor\" likhein.",
    "done": "Aapki mentor request poori ho chuki hai. Nayi request ke liye \"mentor\" likhein.",
}
NO_REQUEST = "Aapki koi mentor request nahi hai. Mentor se madad ke liye \"mentor\" likhein."
WITHDRAWN = "Aapki mentor request wapas le li gayi hai. Ab mentor ise nahi dekh sakte."

_MENTOR = re.compile(r"(?<!\w)mentor(?!\w)|मेंटर|मेन्टर", re.IGNORECASE)
_STATUS = re.compile(r"(?<!\w)status(?!\w)|स्टेटस|स्थिति", re.IGNORECASE)
_WITHDRAW = re.compile(r"(?<!\w)(cancel|withdraw)(?!\w)|कैंसिल|कैंसल|रद्द", re.IGNORECASE)

# Web chat visitors share one demo founder, so each may only see the request they made.
_demo_requests: dict[str, str] = {}


def is_enabled() -> bool:
    """Requests are saved only when mentors have a login through which to see them."""
    return bool(settings.supabase_url and settings.supabase_anon_key)


def find_founder(wa_id: str) -> Optional[FounderDetails]:
    return lookup_founder(_ledger_phone(wa_id))


def submit(wa_id: str, request: HandoffRequest) -> str:
    handoff_id = create_handoff(request)
    if wa_id.startswith(DEMO_PREFIX):
        _demo_requests[wa_id] = handoff_id
    try:
        assign_waiting()
    except Exception:
        # The request is saved; it is assigned when a mentor next opens the dashboard.
        log.exception("Could not assign a mentor yet")
    return handoff_id


def latest_request(wa_id: str) -> Optional[tuple[UUID, UUID, str]]:
    """(request id, founder id, status) of her newest request that she has not withdrawn."""
    only_id = None
    if wa_id.startswith(DEMO_PREFIX):
        only_id = _demo_requests.get(wa_id)
        if only_id is None:
            return None
    phone = _ledger_phone(wa_id).lstrip("+")
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT h.id, h.founder_id, h.status
            FROM public.mentor_handoffs AS h
            JOIN public.founders AS f ON f.id = h.founder_id
            WHERE f.phone_number IN (%s, %s)
              AND h.status <> 'withdrawn'
              AND (%s::uuid IS NULL OR h.id = %s::uuid)
            ORDER BY h.created_at DESC
            LIMIT 1
            """,
            (phone, "+" + phone, only_id, only_id),
        )
        return cur.fetchone()


def open_request_reply(wa_id: str) -> Optional[str]:
    """The reply when she asks for a mentor but already has an open request."""
    latest = latest_request(wa_id)
    if latest is None or latest[2] not in ("pending", "accepted"):
        return None
    return f"{STATUS_TEXT[latest[2]]}\n\n{HOW_TO_FOLLOW_UP}"


def handle_request_command(wa_id: str, text: str) -> Optional[str]:
    """Reply to "mentor status", "mentor cancel" or a repeated request, or None."""
    if _MENTOR.search(text) and _WITHDRAW.search(text):
        latest = latest_request(wa_id)
        if latest and withdraw_handoff(latest[0], latest[1]):
            return WITHDRAWN
        return NO_REQUEST
    if _MENTOR.search(text) and _STATUS.search(text):
        latest = latest_request(wa_id)
        return STATUS_TEXT[latest[2]] if latest else NO_REQUEST
    if is_mentor_intent(text):
        return open_request_reply(wa_id)
    return None


async def notify_founder(phone: str, status: str) -> None:
    """Tell her on WhatsApp. A failed message must not undo the mentor's action."""
    phone = phone.lstrip("+")
    if not phone or phone == settings.demo_founder_phone.lstrip("+"):
        return  # web chat visitors use "mentor status"; Demo Mode never sends WhatsApp
    try:
        await send_text(phone, STATUS_TEXT[status])
    except Exception:
        log.exception("Could not tell the founder about her mentor request")
