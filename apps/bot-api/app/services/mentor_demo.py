
"""Synthetic mentor handoff demo providers."""

from uuid import uuid4, UUID
from threading import RLock
from datetime import datetime, timezone
from typing import Optional
from app.services.founder_lookup import FounderDetails
from app.services.mentor_handoff import HandoffRequest


_demo_handoffs: dict[str, dict] = {}
_lock = RLock()


def get_demo_founder(
    founder_id: str,
) -> FounderDetails:

    return FounderDetails(
        founder_id=UUID(
            "11111111-1111-4111-8111-111111111111"
        ),
        first_name="Demo Founder",
        business_id=UUID(
            "22222222-2222-4222-8222-222222222222"
        ),
        business_name="Demo Papad Business",
        location="Demo Town",
    )


def create_demo_handoff(
    request: HandoffRequest,
) -> str:

    request = HandoffRequest.model_validate(
        request.model_dump()
    )

    handoff_id = str(uuid4())

    record = {
        "id": handoff_id,
        "founderFirstName": "Demo Founder",
        "business": "Demo Papad Business",
        "location": "Demo Town",
        "need": request.need,
        "ledgerHighlights": [],
        "consentGiven": True,
        "ledgerConsent": False,
        "status": "pending",
        "createdAt": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    with _lock:
        _demo_handoffs[handoff_id] = record

    return handoff_id


def list_demo_handoffs() -> list[dict]:

    with _lock:
        return [
            record.copy()
            for record in reversed(
                list(_demo_handoffs.values())
            )
        ]


def get_demo_handoff(
    handoff_id: str,
) -> Optional[dict]:

    with _lock:
        record = _demo_handoffs.get(handoff_id)

        return record.copy() if record else None


def update_demo_handoff_status(
    handoff_id: str,
    status: str,
) -> Optional[dict]:

    allowed_transitions = {
        "pending": {"accepted", "declined"},
        "accepted": {"done"},
        "declined": set(),
        "done": set(),
    }

    with _lock:

        record = _demo_handoffs.get(handoff_id)

        if record is None:
            return None

        current_status = record["status"]

        if status not in allowed_transitions.get(
            current_status, set()
        ):
            raise ValueError(
                "Invalid status transition."
            )

        record["status"] = status

        return record.copy()


def get_demo_handoff_count() -> int:

    with _lock:
        return len(_demo_handoffs)


def clear_demo_handoffs() -> None:

    with _lock:
        _demo_handoffs.clear()
