
import pytest

from app.services.conversation_state import (
    clear_state,
    get_state,
)

from app.services.mentor_flow import (
    is_mentor_intent,
    handle_mentor_flow,
)


@pytest.fixture(autouse=True)
def reset_sessions():
    clear_state("user1")
    clear_state("user2")

    yield

    clear_state("user1")
    clear_state("user2")


@pytest.mark.parametrize(
    "text",
    [
        "I need a mentor",
        "mentor chahiye",
        "human help",
        "talk to someone",
        "मुझे किसी से बात करनी है",
    ],
)
def test_mentor_intent(text):
    assert is_mentor_intent(text)


@pytest.mark.parametrize(
    "text",
    [
        "aaj 40 packet bike",
        "hello",
        "Udyam registration",
    ],
)
def test_normal_message(text):
    assert not is_mentor_intent(text)


def test_normal_message_ignored():
    assert handle_mentor_flow(
        "user1", "hello"
    ) is None


def test_start_mentor_flow():
    result = handle_mentor_flow(
        "user1", "mentor"
    )

    assert result.ready is False
    assert get_state("user1").flow == "mentor"


def test_initial_consent_declined():
    handle_mentor_flow("user1", "mentor")

    result = handle_mentor_flow("user1", "no")

    assert result.ready is False
    assert get_state("user1").flow == "idle"


def test_initial_consent_accepted():
    handle_mentor_flow("user1", "mentor")

    result = handle_mentor_flow("user1", "yes")

    assert result.ready is False
    assert get_state("user1").step == "sharing_consent"


def test_sharing_consent_declined():
    handle_mentor_flow("user1", "mentor")
    handle_mentor_flow("user1", "yes")

    result = handle_mentor_flow("user1", "no")

    assert result.ready is False
    assert get_state("user1").flow == "idle"


def test_sharing_consent_accepted():
    handle_mentor_flow("user1", "mentor")
    handle_mentor_flow("user1", "yes")

    result = handle_mentor_flow("user1", "yes")

    assert result.ready is False
    assert get_state("user1").step == "ledger_consent"


def test_complete_with_ledger_consent():
    handle_mentor_flow("user1", "mentor")
    handle_mentor_flow("user1", "yes")
    handle_mentor_flow("user1", "yes")

    result = handle_mentor_flow("user1", "yes")

    assert result.ready is True
    assert result.consent_given is True
    assert result.ledger_consent is True


def test_complete_without_ledger_consent():
    handle_mentor_flow("user1", "mentor")
    handle_mentor_flow("user1", "yes")
    handle_mentor_flow("user1", "yes")

    result = handle_mentor_flow("user1", "no")

    assert result.ready is True
    assert result.consent_given is True
    assert result.ledger_consent is False


def test_invalid_answer():
    handle_mentor_flow("user1", "mentor")

    result = handle_mentor_flow("user1", "maybe")

    assert result.ready is False
    assert get_state("user1").step == "initial_consent"


def test_cancel():
    handle_mentor_flow("user1", "mentor")

    result = handle_mentor_flow("user1", "cancel")

    assert result.ready is False
    assert get_state("user1").flow == "idle"


def test_user_isolation():
    handle_mentor_flow("user1", "mentor")

    result = handle_mentor_flow("user2", "yes")

    assert result is None
    assert get_state("user2").flow == "idle"
    assert get_state("user1").flow == "mentor"


def test_state_cleared_after_completion():
    handle_mentor_flow("user1", "mentor")
    handle_mentor_flow("user1", "yes")
    handle_mentor_flow("user1", "yes")
    handle_mentor_flow("user1", "no")

    assert get_state("user1").flow == "idle"


def test_numeric_consent():
    handle_mentor_flow("user1", "mentor")
    handle_mentor_flow("user1", "1")
    handle_mentor_flow("user1", "1")

    result = handle_mentor_flow("user1", "2")

    assert result.ready is True
    assert result.ledger_consent is False


def test_no_false_submission_confirmation():
    handle_mentor_flow("user1", "mentor")
    handle_mentor_flow("user1", "yes")
    handle_mentor_flow("user1", "yes")

    result = handle_mentor_flow("user1", "yes")

    assert "abhi bheji nahi gayi" in result.reply
