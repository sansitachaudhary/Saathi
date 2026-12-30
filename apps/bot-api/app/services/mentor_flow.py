"""Consent-based mentor conversation for Saathi."""

import re
from dataclasses import dataclass
from typing import Callable
from typing import Optional
from app.services.conversation_state import (
    get_state,
    update_state,
    clear_state,
)

from app.services.founder_lookup import FounderDetails
from app.services.mentor_handoff import HandoffRequest

from app.services.mentor_summary import (
    build_handoff_request,
    build_approval_message,
    get_need_options,
    parse_need_option,
)


MENTOR_KEYWORDS = {
    "mentor",
    "human help",
    "talk to someone",
    "talk to a person",
    "expert help",
    "mentor chahiye",
    "kisi se baat karni hai",
    "मेंटर",
    "मुझे किसी से बात करनी है",
    "किसी इंसान से बात करनी है",
}

YES = {"yes", "haan", "ha", "हाँ", "हां", "1"}
NO = {"no", "nahi", "nahin", "नहीं", "2"}
CANCEL = {"cancel", "stop", "exit", "बंद"}


@dataclass(frozen=True)
class MentorFlowResult:
    reply: str
    ready: bool = False
    consent_given: bool = False
    ledger_consent: bool = False
    submitted: bool = False
    handoff_id: Optional[str] = None


def is_mentor_intent(text: str) -> bool:

    normalized = " ".join(text.casefold().split())

    return any(
        re.search(
            rf"(?<!\w){re.escape(keyword)}(?!\w)",
            normalized,
        )
        for keyword in MENTOR_KEYWORDS
    )


def start_mentor_flow(
    founder_id: str,
) -> MentorFlowResult:

    clear_state(founder_id)

    update_state(
        founder_id,
        flow="mentor",
        step="initial_consent",
    )

    return MentorFlowResult(
        reply=(
            "Main aapko mentor se connect karne "
            "mein madad kar sakti hoon.\n\n"
            "Kya aap mentor se madad lena chahte hain?\n"
            "1. Haan\n"
            "2. Nahi"
        )
    )


def handle_mentor_flow(
    founder_id: str,
    text: str,
    *,
    profile_provider: Optional[
        Callable[[str], Optional[FounderDetails]]
    ] = None,
    submit_provider: Optional[
        Callable[[HandoffRequest], str]
    ] = None,
) -> Optional[MentorFlowResult]:
    answer = text.strip().casefold()
    state = get_state(founder_id)

    if state.flow not in {"idle", "mentor"}:
        return None

    if state.flow == "idle":
        if is_mentor_intent(text):
            return start_mentor_flow(founder_id)

        return None

    if answer in CANCEL:
        clear_state(founder_id)

        return MentorFlowResult(
            reply="Mentor request cancel kar di gayi hai."
        )

    if state.step == "initial_consent":

        if answer in NO:
            clear_state(founder_id)

            return MentorFlowResult(
                reply="Theek hai. Mentor request band kar di gayi hai."
            )

        if answer in YES:
            update_state(
                founder_id,
                step="sharing_consent",
            )

            return MentorFlowResult(
                reply=(
                    "Mentor ko aapka pehla naam, business, "
                    "location aur business-related zarurat "
                    "batayi jayegi.\n\n"
                    "Kya aap permission dete hain?\n"
                    "1. Haan\n"
                    "2. Nahi"
                )
            )

    elif state.step == "sharing_consent":

        if answer in NO:
            clear_state(founder_id)

            return MentorFlowResult(
                reply=(
                    "Aapki permission ke bina "
                    "koi handoff nahi banaya jayega."
                )
            )

        if answer in YES:
            update_state(
                founder_id,
                step="ledger_consent",
                consent_given=True,
            )

            return MentorFlowResult(
                reply=(
                    "Kya aap business ledger ka summary "
                    "share karne ki permission dete hain?\n\n"
                    "Yeh optional hai.\n"
                    "1. Haan\n"
                    "2. Nahi"
                )
            )

    elif state.step == "ledger_consent":

        if state.data.get("consent_given") is not True:
            clear_state(founder_id)

            return MentorFlowResult(
                reply="Kripya request dobara shuru karein."
            )

        if answer in YES or answer in NO:

            update_state(
                founder_id,
                step="select_need",
                ledger_consent=answer in YES,
            )

            return MentorFlowResult(
                reply=get_need_options()
            )

    elif state.step == "select_need":

        if state.data.get("consent_given") is not True:
            clear_state(founder_id)

            return MentorFlowResult(
                reply="Kripya request dobara shuru karein."
            )

        try:
            need = parse_need_option(text)

        except ValueError:
            return MentorFlowResult(
                reply=(
                    "Kripya valid option select karein.\n\n"
                    + get_need_options()
                )
            )

        if profile_provider is None:
            clear_state(founder_id)

            return MentorFlowResult(
                reply=(
                    "Mentor profile integration abhi "
                    "available nahi hai. "
                    "Koi request submit nahi hui hai."
                )
            )

        try:
            founder = profile_provider(founder_id)

            if founder is None:
                clear_state(founder_id)

                return MentorFlowResult(
                    reply=(
                        "Founder profile available nahi hai. "
                        "Koi request submit nahi hui hai."
                    )
                )

            # Ledger data is deliberately excluded
            # until secure ledger integration is complete.
            request = build_handoff_request(
                founder=founder,
                need=need,
                consent_given=True,
                ledger_consent=False,
                ledger_highlights=[],
            )

            preview = build_approval_message(request)

            update_state(
                founder_id,
                step="final_approval",
                approved_payload=request.model_dump_json(),
            )

            return MentorFlowResult(
                reply=(
                    preview
                    + "\n\nLedger data is request mein "
                    "include nahi kiya gaya hai."
                )
            )

        except Exception:
            clear_state(founder_id)

            return MentorFlowResult(
                reply=(
                    "Summary taiyar nahi ho saki. "
                    "Koi request submit nahi hui hai."
                )
            )

    elif state.step == "final_approval":

        if answer in NO:
            clear_state(founder_id)

            return MentorFlowResult(
                reply="Mentor request cancel kar di gayi hai."
            )

        if answer in YES:

            payload = state.data.get("approved_payload")

            clear_state(founder_id)

            if not payload:
                return MentorFlowResult(
                    reply="Kripya request dobara shuru karein."
                )

            if submit_provider is None:
                return MentorFlowResult(
                    reply=(
                        "Summary approve ho gayi hai. "
                        "Submission abhi available nahi hai."
                    ),
                    ready=True,
                    consent_given=True,
                )

            try:
                request = HandoffRequest.model_validate_json(
                    payload
                )

                handoff_id = submit_provider(request)

                if not handoff_id:
                    raise RuntimeError("Missing handoff ID")

                return MentorFlowResult(
                    reply="Mentor request submit ho gayi hai.",
                    ready=True,
                    consent_given=True,
                    submitted=True,
                    handoff_id=handoff_id,
                )

            except Exception:
                return MentorFlowResult(
                    reply=(
                        "Mentor request ka submission confirm "
                        "nahi ho saka."
                    )
                )

    return MentorFlowResult(
        reply=(
            "Kripya valid option select karein.\n"
            "1. Haan\n"
            "2. Nahi\n\n"
            "Band karne ke liye cancel likhein."
        )
    )