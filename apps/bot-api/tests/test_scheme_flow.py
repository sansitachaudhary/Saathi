
"""Integration tests for Saathi's adaptive Scheme Navigator."""

from datetime import date

import pytest

from schemes_kb import Scheme, SchemeSource
from app.services import scheme_flow as flow
from app.services import scheme_assessment as assessment
from app.services.conversation_state import (
    get_state,
    clear_state,
    update_state,
)


def mock_scheme(scheme_id, status="verified"):
    return Scheme(
        id=scheme_id,
        name=flow.SCHEME_NAMES[scheme_id],
        category="test",
        summary_simple="Synthetic test scheme.",
        source=SchemeSource(
            url="https://example.invalid",
            accessed_on=date.today(),
            verified_by="Test fixture",
            proof_file="synthetic-test.pdf",
        ),
        status=status,
        last_reviewed=date.today(),
    )


@pytest.fixture(autouse=True)
def reset_sessions():
    clear_state("user1")
    clear_state("user2")
    yield
    clear_state("user1")
    clear_state("user2")


@pytest.fixture
def verified_schemes(monkeypatch):
    schemes = [
        mock_scheme("udyam"),
        mock_scheme("mudra"),
        mock_scheme("pmegp"),
        mock_scheme("gst"),
        mock_scheme("fssai"),
    ]

    monkeypatch.setattr(
        assessment,
        "load_schemes",
        lambda include_drafts=False: schemes,
    )

    return schemes


def test_normal_message():
    assert flow.handle_scheme_flow(
        "user1", "Aaj 40 packet bike"
    ) is None


def test_no_verified_schemes(monkeypatch):
    monkeypatch.setattr(
        assessment,
        "load_schemes",
        lambda include_drafts=False: [],
    )

    reply = flow.handle_scheme_flow(
        "user1", "Mudra loan"
    )

    assert "verified" in reply.lower()
    assert get_state("user1").flow == "idle"


def test_draft_scheme_blocked(monkeypatch):
    monkeypatch.setattr(
        assessment,
        "load_schemes",
        lambda include_drafts=False: [
            mock_scheme("udyam", status="draft")
        ],
    )

    reply = flow.handle_scheme_flow(
        "user1", "Udyam registration"
    )

    assert "available nahi" in reply
    assert get_state("user1").flow == "idle"


def test_complete_udyam_conversation(verified_schemes):
    reply = flow.handle_scheme_flow(
        "user1", "Udyam registration"
    )

    assert "investment" in reply.lower()
    assert get_state("user1").data["current_field"] == "investment_amount"

    reply = flow.handle_scheme_flow(
        "user1", "5 lakh"
    )

    assert "turnover" in reply.lower()
    assert get_state("user1").data["investment_amount"] == 500000

    reply = flow.handle_scheme_flow(
        "user1", "10 lakh"
    )

    assert "Micro" in reply
    assert "preliminary" in reply.lower()
    assert get_state("user1").flow == "idle"


def test_first_question_explains_the_scheme(verified_schemes):
    reply = flow.handle_scheme_flow("user1", "Udyam registration")

    assert reply.startswith(flow.SCHEME_INTROS["udyam"])
    assert flow.ASK_INTRO in reply
    assert "investment" in reply.lower()

    # Later questions don't repeat the intro.
    reply = flow.handle_scheme_flow("user1", "5 lakh")
    assert flow.SCHEME_INTROS["udyam"] not in reply


def test_every_intro_has_translations():
    from saathi_ai.translations import TRANSLATIONS

    for text in [*flow.SCHEME_INTROS.values(), flow.ASK_INTRO]:
        assert set(TRANSLATIONS[text]) >= {"hi", "en"}


def test_invalid_answer(verified_schemes):
    flow.handle_scheme_flow("user1", "Udyam registration")

    reply = flow.handle_scheme_flow("user1", "hello")

    assert "Kripya" in reply
    assert get_state("user1").data["current_field"] == "investment_amount"


def test_negative_amount(verified_schemes):
    flow.handle_scheme_flow("user1", "Udyam registration")

    reply = flow.handle_scheme_flow("user1", "-5000")

    assert "Kripya" in reply
    assert "investment_amount" not in get_state("user1").data


def test_user_isolation(verified_schemes):
    flow.handle_scheme_flow("user1", "Udyam registration")
    flow.handle_scheme_flow("user2", "Mudra loan")
    flow.handle_scheme_flow("user1", "5 lakh")

    assert get_state("user1").data["current_field"] == "annual_turnover"
    assert get_state("user2").data["current_field"] == "loan_amount"
    assert "investment_amount" not in get_state("user2").data


def test_cancel_conversation(verified_schemes):
    flow.handle_scheme_flow("user1", "Mudra loan")

    reply = flow.handle_scheme_flow("user1", "cancel")

    assert "band" in reply
    assert get_state("user1").flow == "idle"
    assert get_state("user1").data == {}


def test_requested_scheme_is_remembered(verified_schemes):
    flow.handle_scheme_flow("user1", "Mudra loan")

    assert get_state("user1").data["scheme_id"] == "mudra"


def test_unrelated_scheme_not_recommended(monkeypatch):
    monkeypatch.setattr(
        assessment,
        "load_schemes",
        lambda include_drafts=False: [
            mock_scheme("udyam")
        ],
    )

    reply = flow.handle_scheme_flow("user1", "Mudra loan")

    assert "MUDRA" in reply
    assert "available nahi" in reply
    assert get_state("user1").flow == "idle"


def test_multiple_scheme_selection(verified_schemes):
    reply = flow.handle_scheme_flow("user1", "Mudra aur PMEGP")

    assert "1. MUDRA" in reply
    assert "2. PMEGP" in reply

    flow.handle_scheme_flow("user1", "2")

    assert get_state("user1").data["scheme_id"] == "pmegp"
    assert get_state("user1").data["current_field"] == "age"


def test_invalid_scheme_selection():
    flow.handle_scheme_flow("user1", "Mudra aur PMEGP")

    reply = flow.handle_scheme_flow("user1", "9")

    assert "valid scheme number" in reply
    assert get_state("user1").step == "select_scheme"


def test_cancel_scheme_selection():
    flow.handle_scheme_flow("user1", "Mudra aur PMEGP")
    flow.handle_scheme_flow("user1", "cancel")

    assert get_state("user1").flow == "idle"


def test_switch_scheme(verified_schemes):
    flow.handle_scheme_flow("user1", "Mudra loan")
    flow.handle_scheme_flow("user1", "5 lakh")
    flow.handle_scheme_flow("user1", "switch Udyam")

    state = get_state("user1")

    assert state.data["scheme_id"] == "udyam"
    assert state.data["current_field"] == "investment_amount"
    assert "loan_amount" not in state.data


def test_general_discovery(verified_schemes):
    reply = flow.handle_scheme_flow(
        "user1", "Government scheme batao"
    )

    assert "Udyam" in reply
    assert "MUDRA" in reply
    assert "PMEGP" in reply
    assert get_state("user1").step == "select_scheme"


def test_general_discovery_excludes_drafts(monkeypatch):
    monkeypatch.setattr(
        assessment,
        "load_schemes",
        lambda include_drafts=False: [
            mock_scheme("udyam"),
            mock_scheme("mudra", status="draft"),
        ],
    )

    reply = flow.handle_scheme_flow(
        "user1", "Government scheme batao"
    )

    assert "Udyam" in reply
    assert "MUDRA" not in reply


def test_general_discovery_no_verified_schemes(monkeypatch):
    monkeypatch.setattr(
        assessment,
        "load_schemes",
        lambda include_drafts=False: [],
    )

    reply = flow.handle_scheme_flow(
        "user1", "Government scheme batao"
    )

    assert "available nahi" in reply
    assert get_state("user1").flow == "idle"


def test_pmegp_age_exclusion(verified_schemes):
    flow.handle_scheme_flow("user1", "PMEGP")

    reply = flow.handle_scheme_flow("user1", "17")

    assert "18" in reply
    assert get_state("user1").flow == "idle"


def test_pmegp_conditional_education(verified_schemes):
    flow.handle_scheme_flow("user1", "PMEGP")
    flow.handle_scheme_flow("user1", "32")
    flow.handle_scheme_flow("user1", "haan")
    flow.handle_scheme_flow("user1", "nahi")
    flow.handle_scheme_flow("user1", "1")

    reply = flow.handle_scheme_flow("user1", "15 lakh")

    assert get_state("user1").data["current_field"] == "education_level"
    assert "padhai" in reply

    reply = flow.handle_scheme_flow("user1", "12")

    assert "potential match" in reply
    assert get_state("user1").flow == "idle"


def test_mudra_conditional_tarun_question(verified_schemes):
    flow.handle_scheme_flow("user1", "Mudra loan")
    flow.handle_scheme_flow("user1", "15 lakh")
    flow.handle_scheme_flow("user1", "1")

    reply = flow.handle_scheme_flow("user1", "1")

    assert "Tarun" in reply
    assert get_state("user1").data["current_field"] == "has_repaid_tarun"

    reply = flow.handle_scheme_flow("user1", "nahi")

    assert "repayment" in reply.lower()
    assert get_state("user1").flow == "idle"


def test_fssai_non_food_business(verified_schemes):
    flow.handle_scheme_flow("user1", "FSSAI")

    reply = flow.handle_scheme_flow("user1", "nahi")

    assert "food business" in reply.lower()
    assert get_state("user1").flow == "idle"


def test_gst_manual_review(verified_schemes):
    flow.handle_scheme_flow("user1", "GST")
    flow.handle_scheme_flow("user1", "10 lakh")
    flow.handle_scheme_flow("user1", "Delhi")
    flow.handle_scheme_flow("user1", "1")

    reply = flow.handle_scheme_flow("user1", "nahi")

    assert "official" in reply.lower()
    assert get_state("user1").flow == "idle"


def test_other_conversation_not_interrupted():
    update_state(
        "user1",
        flow="ledger",
        step="amount",
    )

    reply = flow.handle_scheme_flow("user1", "Mudra loan")

    assert reply is None
    assert get_state("user1").flow == "ledger"


def test_cancel_idle_conversation():
    assert flow.handle_scheme_flow(
        "user1", "cancel"
    ) is None
