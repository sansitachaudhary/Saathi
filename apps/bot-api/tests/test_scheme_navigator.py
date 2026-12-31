
from types import SimpleNamespace

import pytest

from app.services import scheme_navigator as nav
from schemes_kb import FounderProfile


@pytest.mark.parametrize(
    "message",
    [
        "Mujhe business ke liye loan chahiye",
        "Mujhe Mudra loan chahiye",
        "Mujhe sarkari yojana chahiye",
        "How to register for GST?",
        "FSSAI registration",
        "PMEGP subsidy",
        "UDYAM",
        "मुझे लोन चाहिए",
    ],
)
def test_scheme_intent(message):
    assert nav.is_scheme_intent(message) is True


@pytest.mark.parametrize(
    "message",
    [
        "aaj 40 packet bike",
        "hello",
        "thank you",
        "aaj 500 rupaye kamaye",
        "",
    ],
)
def test_normal_message(message):
    assert nav.is_scheme_intent(message) is False


def test_normal_message_returns_none():
    assert nav.get_scheme_reply("hello") is None


def test_no_verified_schemes(monkeypatch):
    monkeypatch.setattr(
        nav,
        "find_verified_matches",
        lambda profile, scheme_id=None: [],
    )

    reply = nav.get_scheme_reply("Mudra loan")

    assert reply is not None
    assert "verified" in reply.lower()


def test_draft_schemes_are_excluded(monkeypatch):
    draft = SimpleNamespace(
        scheme=SimpleNamespace(status="draft")
    )

    verified = SimpleNamespace(
        scheme=SimpleNamespace(status="verified")
    )

    def fake_match(profile, include_drafts=False):
        assert include_drafts is False
        return [draft, verified]

    monkeypatch.setattr(
        nav, "match_schemes", fake_match
    )

    results = nav.find_verified_matches(
        FounderProfile()
    )

    assert results == [verified]


def test_verified_scheme_starts_conversation(monkeypatch):
    monkeypatch.setattr(
        nav,
        "find_verified_matches",
        lambda profile, scheme_id=None: [object()],
    )

    reply = nav.get_scheme_reply("Mudra loan")

    assert reply is not None
    assert "business" in reply.lower()


def test_detect_mudra():
    assert nav.detect_scheme_id(
        "Mujhe Mudra loan chahiye"
    ) == "mudra"


def test_detect_udyam():
    assert nav.detect_scheme_id(
        "Udyam registration kaise kare"
    ) == "udyam"


def test_detect_fssai():
    assert nav.detect_scheme_id(
        "Food licence chahiye"
    ) == "fssai"


def test_detect_gst():
    assert nav.detect_scheme_id(
        "GST registration karna hai"
    ) == "gst"


def test_detect_pmegp():
    assert nav.detect_scheme_id(
        "PMEGP subsidy chahiye"
    ) == "pmegp"


def test_detect_multiple_schemes():
    assert set(nav.detect_scheme_ids(
        "Mudra aur PMEGP"
    )) == {"mudra", "pmegp"}


def test_no_specific_scheme():
    assert nav.detect_scheme_id(
        "Aaj 40 packet bike"
    ) is None


def test_general_scheme_request():
    assert nav.is_scheme_intent(
        "Koi government scheme batao"
    )
    assert nav.detect_scheme_id(
        "Koi government scheme batao"
    ) is None


def test_multiple_scheme_reply():
    reply = nav.get_scheme_reply(
        "Mudra aur PMEGP"
    )
    assert "pehle" in reply


def test_specific_scheme_unavailable(monkeypatch):
    monkeypatch.setattr(
        nav,
        "find_verified_matches",
        lambda profile, scheme_id=None: [],
    )

    reply = nav.get_scheme_reply("Mudra loan")

    assert "MUDRA" in reply
    assert "verified" in reply


def test_no_partial_word_match():
    assert nav.detect_scheme_id(
        "adjust the amount"
    ) is None

@pytest.mark.parametrize(
    "message",
    [
        "gst bhara 500",
        "GST bhara 500",
        "paid 500 GST",
        "GST paid 1500",
        "gst ke 500 rupaye diye",
        "जीएसटी भरा 500",
        "loan repayment paid 2000",
        "GST ka 500 pay kiya",
        "GST ka 500 jama kiya",
        "जीएसटी का 500 पे किया",
        "जीएसटी के ₹500 पे किए",
        "जीएसटी के पाँच सौ रुपये दिए",
        "GST ke paanch sau rupaye diye",
        "जीएसटी के दो हज़ार रुपये जमा किए",
        "GST ki fees 500 di",
    ],
)
def test_expense_not_scheme_intent(message):
    assert nav.is_expense_intent(message) is True
    assert nav.is_scheme_intent(message) is False
    assert nav.get_scheme_reply(message) is None


@pytest.mark.parametrize(
    "message",
    [
        "GST registration kaise kare",
        "GST documents",
        "How to register for GST?",
        "GST kaise bhare 500?",
        "GST kya hai",
        "जीएसटी क्या है",
        "Mudra mein 50000 kitne logon ko diye",
        "मुद्रा लोन में एक लाख मिलेगा",
        "Mujhe Mudra loan chahiye",
        "Udyam registration",
    ],
)
def test_scheme_requests_still_work(message):
    assert nav.is_scheme_intent(message) is True


def test_gst_expense_bypasses_scheme_flow():
    from uuid import uuid4
    from app.services.scheme_flow import handle_scheme_flow
    from app.services.conversation_state import clear_state

    founder_id = str(uuid4())

    try:
        assert handle_scheme_flow(
            founder_id, "gst bhara 500"
        ) is None
    finally:
        clear_state(founder_id)

def test_gst_hindi_payment_is_expense():
    from app.services.scheme_navigator import (
        is_expense_intent,
        is_scheme_intent,
    )

    text = "जीएसटी के 500 रुपये दिए"

    assert is_expense_intent(text) is True
    assert is_scheme_intent(text) is False


def test_gst_registration_remains_scheme():
    from app.services.scheme_navigator import (
        is_expense_intent,
        is_scheme_intent,
    )

    text = "GST registration कैसे करें"

    assert is_expense_intent(text) is False
    assert is_scheme_intent(text) is True