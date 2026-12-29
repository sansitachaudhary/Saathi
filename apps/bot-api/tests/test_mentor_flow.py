
from uuid import UUID
from unittest.mock import Mock

import pytest

from app.services.conversation_state import (
    get_state,
    update_state,
    clear_state,
)

from app.services.founder_lookup import FounderDetails

from app.services.mentor_flow import (
    handle_mentor_flow,
    is_mentor_intent,
)


USER = "user1"
HANDOFF_ID = "test-handoff-001"


@pytest.fixture(autouse=True)
def reset_sessions():
    clear_state("user1")
    clear_state("user2")

    yield

    clear_state("user1")
    clear_state("user2")


@pytest.fixture
def founder():
    return FounderDetails(
        founder_id=UUID(
            "11111111-1111-4111-8111-111111111111"
        ),
        first_name="Demo",
        business_id=UUID(
            "22222222-2222-4222-8222-222222222222"
        ),
        business_name="Demo Papad Business",
        location="Demo Town",
    )


@pytest.fixture
def profile_provider(founder):
    return Mock(return_value=founder)


@pytest.fixture
def submit_provider():
    return Mock(return_value=HANDOFF_ID)


def reach_need_selection(
    user=USER,
    ledger_answer="no",
):
    handle_mentor_flow(user, "mentor")
    handle_mentor_flow(user, "yes")
    handle_mentor_flow(user, "yes")

    return handle_mentor_flow(
        user,
        ledger_answer,
    )


def reach_approval(profile_provider):
    reach_need_selection()

    return handle_mentor_flow(
        USER,
        "1",
        profile_provider=profile_provider,
    )


@pytest.mark.parametrize(
    "text",
    [
        "mentor",
        "mentor chahiye",
        "human help",
        "expert help",
        "talk to someone",
    ],
)
def test_mentor_intent(text):
    assert is_mentor_intent(text) is True


@pytest.mark.parametrize(
    "text",
    [
        "aaj 40 packet bike",
        "hello",
        "Udyam registration",
    ],
)
def test_normal_intent(text):
    assert is_mentor_intent(text) is False


def test_normal_message_ignored():
    assert handle_mentor_flow(
        USER, "hello"
    ) is None


def test_start_mentor_flow():
    result = handle_mentor_flow(
        USER, "mentor"
    )

    assert result is not None
    assert result.submitted is False
    assert get_state(USER).flow == "mentor"
    assert get_state(USER).step == "initial_consent"


def test_initial_consent_declined():
    handle_mentor_flow(USER, "mentor")
    handle_mentor_flow(USER, "no")

    assert get_state(USER).flow == "idle"


def test_initial_consent_accepted():
    handle_mentor_flow(USER, "mentor")
    handle_mentor_flow(USER, "yes")

    assert get_state(USER).step == "sharing_consent"


def test_sharing_consent_declined():
    handle_mentor_flow(USER, "mentor")
    handle_mentor_flow(USER, "yes")

    result = handle_mentor_flow(USER, "no")

    assert result.submitted is False
    assert get_state(USER).flow == "idle"


def test_sharing_consent_accepted():
    handle_mentor_flow(USER, "mentor")
    handle_mentor_flow(USER, "yes")
    handle_mentor_flow(USER, "yes")

    state = get_state(USER)

    assert state.step == "ledger_consent"
    assert state.data["consent_given"] is True


@pytest.mark.parametrize(
    "answer, expected",
    [
        ("yes", True),
        ("no", False),
    ],
)
def test_ledger_consent(answer, expected):
    result = reach_need_selection(
        ledger_answer=answer
    )

    state = get_state(USER)

    assert state.step == "select_need"
    assert state.data["ledger_consent"] is expected
    assert result.ready is False
    assert result.submitted is False


def test_need_options():
    result = reach_need_selection()

    assert "Funding" in result.reply
    assert "Marketing" in result.reply
    assert "registration" in result.reply


def test_invalid_need():
    reach_need_selection()

    result = handle_mentor_flow(USER, "99")

    assert "valid option" in result.reply
    assert get_state(USER).step == "select_need"


def test_numeric_consent():
    handle_mentor_flow(USER, "mentor")
    handle_mentor_flow(USER, "1")
    handle_mentor_flow(USER, "1")
    handle_mentor_flow(USER, "2")

    state = get_state(USER)

    assert state.step == "select_need"
    assert state.data["ledger_consent"] is False


def test_cancel_request():
    reach_need_selection()

    result = handle_mentor_flow(USER, "cancel")

    assert result.submitted is False
    assert get_state(USER).flow == "idle"


def test_invalid_consent():
    handle_mentor_flow(USER, "mentor")

    result = handle_mentor_flow(USER, "maybe")

    assert "valid option" in result.reply
    assert get_state(USER).step == "initial_consent"


def test_user_isolation():
    handle_mentor_flow("user1", "mentor")
    handle_mentor_flow("user1", "yes")
    handle_mentor_flow("user2", "mentor")

    assert get_state(
        "user1"
    ).step == "sharing_consent"

    assert get_state(
        "user2"
    ).step == "initial_consent"


def test_other_flow_not_interrupted():
    update_state(
        USER,
        flow="scheme",
        step="eligibility_question",
    )

    assert handle_mentor_flow(
        USER, "mentor"
    ) is None

    assert get_state(USER).flow == "scheme"


def test_profile_provider_unavailable():
    reach_need_selection()

    result = handle_mentor_flow(USER, "1")

    assert result.submitted is False
    assert "available nahi" in result.reply
    assert get_state(USER).flow == "idle"


def test_founder_not_found():
    reach_need_selection()

    provider = Mock(return_value=None)

    result = handle_mentor_flow(
        USER,
        "1",
        profile_provider=provider,
    )

    assert result.submitted is False
    assert get_state(USER).flow == "idle"


def test_profile_lookup_failure():
    reach_need_selection()

    provider = Mock(
        side_effect=RuntimeError("Database unavailable")
    )

    result = handle_mentor_flow(
        USER,
        "1",
        profile_provider=provider,
    )

    assert result.submitted is False
    assert get_state(USER).flow == "idle"


def test_summary_preview(profile_provider):
    result = reach_approval(profile_provider)

    assert "Demo Papad Business" in result.reply
    assert "Demo Town" in result.reply
    assert "funding" in result.reply
    assert result.submitted is False

    assert get_state(
        USER
    ).step == "final_approval"


def test_internal_ids_not_in_preview(
    profile_provider,
    founder,
):
    result = reach_approval(profile_provider)

    assert str(
        founder.founder_id
    ) not in result.reply

    assert str(
        founder.business_id
    ) not in result.reply


def test_no_submission_before_approval(
    profile_provider,
    submit_provider,
):
    reach_need_selection()

    result = handle_mentor_flow(
        USER,
        "1",
        profile_provider=profile_provider,
        submit_provider=submit_provider,
    )

    assert result.submitted is False
    submit_provider.assert_not_called()


def test_final_approval(
    profile_provider,
    submit_provider,
):
    reach_approval(profile_provider)

    result = handle_mentor_flow(
        USER,
        "yes",
        submit_provider=submit_provider,
    )

    assert result.ready is True
    assert result.consent_given is True
    assert result.submitted is True
    assert result.handoff_id == HANDOFF_ID

    submit_provider.assert_called_once()

    assert get_state(USER).flow == "idle"


def test_final_approval_declined(
    profile_provider,
    submit_provider,
):
    reach_approval(profile_provider)

    result = handle_mentor_flow(
        USER,
        "no",
        submit_provider=submit_provider,
    )

    assert result.submitted is False
    submit_provider.assert_not_called()

    assert get_state(USER).flow == "idle"


def test_approved_payload(
    profile_provider,
    submit_provider,
    founder,
):
    reach_approval(profile_provider)

    handle_mentor_flow(
        USER,
        "yes",
        submit_provider=submit_provider,
    )

    request = submit_provider.call_args.args[0]

    assert request.founder_id == founder.founder_id
    assert request.business == founder.business_name
    assert request.consent_given is True
    assert request.ledger_highlights == []


def test_ledger_excluded_until_integrated(
    profile_provider,
    submit_provider,
):
    reach_need_selection(
        ledger_answer="yes"
    )

    handle_mentor_flow(
        USER,
        "1",
        profile_provider=profile_provider,
    )

    handle_mentor_flow(
        USER,
        "yes",
        submit_provider=submit_provider,
    )

    request = submit_provider.call_args.args[0]

    assert request.ledger_consent is False
    assert request.ledger_highlights == []


def test_submission_provider_unavailable(
    profile_provider,
):
    reach_approval(profile_provider)

    result = handle_mentor_flow(USER, "yes")

    assert result.ready is True
    assert result.submitted is False
    assert result.handoff_id is None


def test_submission_failure(profile_provider):
    reach_approval(profile_provider)

    provider = Mock(
        side_effect=RuntimeError("Submission failed")
    )

    result = handle_mentor_flow(
        USER,
        "yes",
        submit_provider=provider,
    )

    assert result.submitted is False
    assert result.handoff_id is None
    assert get_state(USER).flow == "idle"


def test_missing_handoff_id(profile_provider):
    reach_approval(profile_provider)

    provider = Mock(return_value="")

    result = handle_mentor_flow(
        USER,
        "yes",
        submit_provider=provider,
    )

    assert result.submitted is False


def test_repeated_approval(
    profile_provider,
    submit_provider,
):
    reach_approval(profile_provider)

    handle_mentor_flow(
        USER,
        "yes",
        submit_provider=submit_provider,
    )

    handle_mentor_flow(
        USER,
        "yes",
        submit_provider=submit_provider,
    )

    submit_provider.assert_called_once()


def test_no_false_submission_confirmation(
    profile_provider,
):
    result = reach_approval(profile_provider)

    assert "abhi submit nahi hui" in result.reply
    assert result.submitted is False
