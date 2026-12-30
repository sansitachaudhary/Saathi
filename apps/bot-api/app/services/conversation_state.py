
"""Temporary conversation state for Saathi."""

from dataclasses import dataclass, field
from threading import RLock
from time import monotonic
from typing import Any
from typing import Optional

SESSION_TTL = 30 * 60


@dataclass
class ConversationState:
    flow: str = "idle"
    step: str = "start"
    data: dict[str, Any] = field(default_factory=dict)
    updated_at: float = field(default_factory=monotonic)


_sessions: dict[str, ConversationState] = {}
_lock = RLock()


def get_state(founder_id: str) -> ConversationState:
    """Get or create an isolated founder session."""

    with _lock:
        now = monotonic()

        expired = [
            key for key, state in _sessions.items()
            if now - state.updated_at > SESSION_TTL
        ]

        for key in expired:
            del _sessions[key]

        if founder_id not in _sessions:
            _sessions[founder_id] = ConversationState()

        state = _sessions[founder_id]
        state.updated_at = now

        return state


def update_state(
    founder_id: str,
    *,
    flow: Optional[str] = None,
    step: Optional[str] = None,
    **data: Any,
) -> ConversationState:
    """Update a founder's conversation."""

    with _lock:
        state = get_state(founder_id)

        if flow is not None:
            state.flow = flow

        if step is not None:
            state.step = step

        state.data.update(data)
        state.updated_at = monotonic()

        return state


def clear_state(founder_id: str) -> None:
    """Reset one founder's conversation."""

    with _lock:
        _sessions.pop(founder_id, None)
