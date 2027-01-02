"""Saved mentor requests: the login-protected API, founder commands and notifications."""
from contextlib import contextmanager
from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException

from app.api import mentor_dashboard as api
from app.config import settings
from app.schemas.messages import IncomingMessage
from app.services import mentor_requests as requests
from app.services.conversation_state import clear_state
from app.services.founder_lookup import FounderDetails
from app.services.router import handle_message
from app.whatsapp.client import OUTBOX

MENTOR = uuid4()
FOUNDER = uuid4()
HANDOFF = uuid4()
LOGIN = {"Authorization": "Bearer good-token"}
RECORD = {"id": str(HANDOFF), "status": "accepted"}


@pytest.fixture(autouse=True)
def mentor_login(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", "http://supabase.test")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon")
    monkeypatch.setattr(api.assignments, "assign_waiting", lambda: None)

    async def user_id(token):
        if token != "good-token":
            raise HTTPException(status_code=401)
        return MENTOR

    monkeypatch.setattr(api, "fetch_user_id", user_id)
    monkeypatch.setattr(api.assignments, "get_mentor_name", lambda uid: "Asha" if uid == MENTOR else None)


def test_list_is_for_the_logged_in_mentor(client, monkeypatch):
    asked = []
    monkeypatch.setattr(api.assignments, "list_handoffs", lambda uid: asked.append(uid) or [RECORD])
    r = client.get("/api/mentor/handoffs", headers=LOGIN)
    assert r.json() == {"mentor": "Asha", "handoffs": [RECORD]}
    assert asked == [MENTOR]


@pytest.mark.parametrize("headers", [{}, {"Authorization": "good-token"}, {"Authorization": "Bearer bad"}])
def test_login_is_required(client, headers):
    url = f"/api/mentor/handoffs/{HANDOFF}"
    assert client.get("/api/mentor/handoffs", headers=headers).status_code == 401
    assert client.get(url, headers=headers).status_code == 401
    assert client.patch(url, json={"status": "accepted"}, headers=headers).status_code == 401


def test_a_login_that_is_not_a_mentor_is_refused(client, monkeypatch):
    monkeypatch.setattr(api.assignments, "get_mentor_name", lambda uid: None)
    assert client.get("/api/mentor/handoffs", headers=LOGIN).status_code == 403


def test_api_is_off_until_login_is_set_up(client, monkeypatch):
    monkeypatch.setattr(settings, "supabase_anon_key", "")
    assert client.get("/api/mentor/handoffs", headers=LOGIN).status_code == 404


@pytest.mark.parametrize("supabase_status,expected", [(401, 401), (403, 401), (500, 503)])
@pytest.mark.asyncio
async def test_supabase_answers(monkeypatch, supabase_status, expected):
    monkeypatch.undo()
    real = httpx.AsyncClient
    monkeypatch.setattr(settings, "supabase_url", "http://supabase.test")
    monkeypatch.setattr(api.httpx, "AsyncClient", lambda **kw: real(
        transport=httpx.MockTransport(lambda request: httpx.Response(supabase_status))))
    with pytest.raises(HTTPException) as e:
        await api.fetch_user_id("token")
    assert e.value.status_code == expected


def test_someone_elses_request_is_not_found(client, monkeypatch):
    monkeypatch.setattr(api.assignments, "get_handoff", lambda hid, uid: None)
    monkeypatch.setattr(api.assignments, "update_status", lambda hid, uid, s: None)
    url = f"/api/mentor/handoffs/{HANDOFF}"
    assert client.get(url, headers=LOGIN).status_code == 404
    assert client.patch(url, json={"status": "accepted"}, headers=LOGIN).status_code == 404


def test_update_tells_the_founder_and_hides_her_number(client, monkeypatch):
    monkeypatch.setattr(api.assignments, "update_status", lambda hid, uid, s: (RECORD, "+919999999999"))
    r = client.patch(f"/api/mentor/handoffs/{HANDOFF}", json={"status": "accepted"}, headers=LOGIN)
    assert r.json() == RECORD
    assert OUTBOX == [{"to": "919999999999", "body": requests.STATUS_TEXT["accepted"]}]


def test_invalid_change_is_refused(client, monkeypatch):
    monkeypatch.setattr(api.assignments, "update_status", lambda hid, uid, s: None)
    monkeypatch.setattr(api.assignments, "get_handoff", lambda hid, uid: RECORD)
    r = client.patch(f"/api/mentor/handoffs/{HANDOFF}", json={"status": "accepted"}, headers=LOGIN)
    assert r.status_code == 409
    assert OUTBOX == []


@pytest.mark.asyncio
async def test_demo_founder_never_gets_whatsapp(monkeypatch):
    monkeypatch.setattr(settings, "demo_founder_phone", "919999999999")
    await requests.notify_founder("+919999999999", "accepted")
    assert OUTBOX == []


@pytest.mark.asyncio
async def test_failed_notification_is_not_an_error(monkeypatch):
    async def fail(to, body):
        raise httpx.ConnectError("down")
    monkeypatch.setattr(requests, "send_text", fail)
    await requests.notify_founder("919999999999", "accepted")


# ---------- founder conversation ----------

async def say(text, wa_id="919999999999"):
    OUTBOX.clear()
    await handle_message(IncomingMessage(wa_id=wa_id, message_id=str(uuid4()), type="text", text=text))
    return OUTBOX[-1]["body"]


@pytest.fixture
def founder(monkeypatch):
    """A founder whose saved requests live in a dict instead of the database."""
    clear_state("919999999999")
    saved = {}

    def create(request):
        saved[HANDOFF] = request
        return str(HANDOFF)

    monkeypatch.setattr(requests, "lookup_founder", lambda phone: FounderDetails(
        FOUNDER, "Sunita", uuid4(), "Papad", "Barabanki"))
    monkeypatch.setattr(requests, "create_handoff", create)
    monkeypatch.setattr(requests, "assign_waiting", lambda: None)
    monkeypatch.setattr(requests, "latest_request",
                        lambda wa_id: (HANDOFF, FOUNDER, "pending") if saved else None)
    monkeypatch.setattr(requests, "withdraw_handoff", lambda hid, fid: bool(saved.pop(hid, None)))
    yield saved
    clear_state("919999999999")


@pytest.mark.asyncio
async def test_request_status_and_withdrawal(founder):
    assert await say("mentor status") == requests.NO_REQUEST
    for text in ("mentor chahiye", "haan", "haan", "nahi"):
        await say(text)
    assert "Sunita" in await say("2")
    assert founder == {}  # nothing is saved before the final yes
    assert requests.HOW_TO_FOLLOW_UP in await say("haan")
    assert founder[HANDOFF].founder_id == FOUNDER

    assert await say("mentor status") == requests.STATUS_TEXT["pending"]
    assert requests.STATUS_TEXT["pending"] in await say("mentor chahiye")  # no second request
    assert await say("mentor cancel") == requests.WITHDRAWN
    assert founder == {}
    assert await say("मेंटर कैंसिल") == requests.NO_REQUEST


@pytest.mark.asyncio
async def test_saved_even_if_no_mentor_can_be_assigned(founder, monkeypatch):
    def fail():
        raise RuntimeError
    monkeypatch.setattr(requests, "assign_waiting", fail)
    for text in ("mentor", "haan", "haan", "nahi", "1"):
        await say(text)
    assert "submit ho gayi" in await say("haan")

def test_demo_visitors_cannot_access_real_mentor_requests(monkeypatch):

    def forbidden(*args, **kwargs):
        pytest.fail("Public demo attempted to access real mentor data")

    monkeypatch.setattr(requests, "lookup_founder", forbidden)
    monkeypatch.setattr(requests, "get_connection", forbidden)
    monkeypatch.setattr(requests, "create_handoff", forbidden)
    monkeypatch.setattr(requests, "withdraw_handoff", forbidden)
    monkeypatch.setattr(requests, "assign_waiting", forbidden)

    for session in ("visitor_a", "visitor_b"):

        wa_id = requests.DEMO_PREFIX + session

        assert requests.find_founder(wa_id) is None
        assert requests.latest_request(wa_id) is None
        assert requests.open_request_reply(wa_id) is None

        assert requests.handle_request_command(
            wa_id, "mentor status"
        ) is None

        assert requests.handle_request_command(
            wa_id, "mentor cancel"
        ) is None

        with pytest.raises(PermissionError):
            requests.submit(wa_id, None)