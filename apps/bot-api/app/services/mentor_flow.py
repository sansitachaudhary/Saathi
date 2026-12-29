
"""Consent-based mentor conversation for Saathi."""

import re
from dataclasses import dataclass

from app.services.conversation_state import (
    get_state,
    update_state,
    clear_state,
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
            "Main aapko ek experienced mentor "
            "se connect karne mein madad kar sakti hoon.\n\n"
            "Kya aap mentor se madad lena chahte hain?\n"
            "1. Haan\n"
            "2. Nahi"
        )
    )


def handle_mentor_flow(
    founder_id: str,
    text: str,
) -> MentorFlowResult | None:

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
            reply=(
                "Mentor request cancel kar di gayi hai. "
                "Koi jaankari share nahi ki gayi."
            )
        )

    if state.step == "initial_consent":

        if answer in NO:
            clear_state(founder_id)

            return MentorFlowResult(
                reply=(
                    "Theek hai. Aap jab chahein "
                    "mentor ki madad maang sakte hain."
                )
            )

        if answer in YES:
            update_state(
                founder_id,
                step="sharing_consent",
            )

            return MentorFlowResult(
                reply=(
                    "Mentor ko aapka pehla naam, "
                    "business, shehar ya gaon, "
                    "aur aapki business-related zarurat "
                    "batayi jayegi.\n\n"
                    "Aapka phone number aur ledger "
                    "bina alag permission share nahi hoga.\n\n"
                    "Kya aap is summary ko share "
                    "karne ki permission dete hain?\n"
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
                    "Kya mentor ko aapke business "
                    "ledger ka ek summary point "
                    "bhi dikhaya ja sakta hai?\n\n"
                    "Yeh optional hai.\n"
                    "1. Haan\n"
                    "2. Nahi"
                )
            )

    elif state.step == "ledger_consent":

        if state.data.get("consent_given") is not True:
            clear_state(founder_id)

            return MentorFlowResult(
                reply="Kripya mentor request dobara shuru karein."
            )

        if answer in YES or answer in NO:

            ledger_consent = answer in YES

            clear_state(founder_id)

            return MentorFlowResult(
                reply=(
                    "Aapki permission mil gayi hai. "
                    "Mentor request abhi bheji nahi gayi hai."
                ),
                ready=True,
                consent_given=True,
                ledger_consent=ledger_consent,
            )

    return MentorFlowResult(
        reply=(
            "Kripya valid option select karein.\n"
            "1. Haan\n"
            "2. Nahi\n\n"
            "Band karne ke liye cancel likhein."
        )
    )
