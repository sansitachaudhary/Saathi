from collections import OrderedDict

_MAX_SEEN = 10_000
_seen: OrderedDict[str, None] = OrderedDict()

def is_duplicate(message_id: str) -> bool:
    """Return True if this message_id was already seen; otherwise remember it."""
    if message_id in _seen:
        return True
    _seen[message_id] = None
    if len(_seen) > _MAX_SEEN:
        _seen.popitem(last=False)  # drop the oldest entry
    return False

def reset() -> None:
    _seen.clear()