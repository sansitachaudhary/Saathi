from collections import OrderedDict
from threading import RLock
from time import monotonic
from uuid import uuid4

from packages.db.ledger.validators import validate_transaction


PREFIX = "demo:"
TTL = 30 * 60
MAX_SESSIONS = 500
MAX_ROWS = 200

_lock = RLock()
_sessions = OrderedDict()


def discard(session):
    with _lock:
        _sessions.pop(session, None)


def touch(session):

    expired = []

    with _lock:
        _rows(session, expired)

    return expired


def _rows(session, expired=None):

    if not session.startswith(PREFIX):
        raise ValueError("Expected a web demo session.")

    now = monotonic()

    while (
        _sessions
        and next(iter(_sessions.values()))[0] <= now - TTL
    ):

        key, _ = _sessions.popitem(last=False)

        if expired is not None:
            expired.append(key)

    _, rows = _sessions.pop(session, (now, {}))

    if len(_sessions) >= MAX_SESSIONS:

        key, _ = _sessions.popitem(last=False)

        if expired is not None:
            expired.append(key)

    _sessions[session] = (now, rows)

    return rows


def add(session, data):

    entry = validate_transaction(data)

    with _lock:

        rows = _rows(session)

        if len(rows) >= MAX_ROWS:
            raise ValueError("Demo ledger full.")

        key = str(uuid4())

        rows[key] = (
            key,
            session,
            entry["transaction_type"],
            entry["amount"],
            entry["quantity"],
            entry["description"],
            entry["transaction_date"],
            "pending",
        )

        return rows[key]


def read(session, status):

    with _lock:

        return [
            row
            for row in _rows(session).values()
            if row[7] == status
        ]


def finish(
    session,
    business_id,
    transaction_id,
    status,
):

    with _lock:

        rows = _rows(session)

        key = str(transaction_id)

        row = rows.get(key)

        if (
            business_id != session
            or not row
            or row[7] != "pending"
            or status not in {"confirmed", "rejected"}
        ):
            raise ValueError("Demo entry unavailable.")

        rows[key] = (*row[:7], status)

        return rows[key]