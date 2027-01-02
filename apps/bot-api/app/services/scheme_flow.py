
"""Adaptive multi-turn Scheme Navigator for Saathi."""

from app.services.scheme_guidance import get_scheme_guidance
from app.services.conversation_state import (
    get_state,
    update_state,
    clear_state,
)

from app.services.scheme_navigator import (
    is_scheme_intent,
    is_expense_intent,
    detect_scheme_ids,
    SCHEME_NAMES,
)

from app.services.scheme_assessment import (
    assess_scheme,
    build_profile,
    get_verified_scheme,
)

from app.services.scheme_questions import (
    parse_answer,
    get_invalid_answer_reply,
)

from typing import Optional

# Said once before the first question, so she knows what the scheme is and why we ask.
# Each line is its own paragraph so the language picker can translate it without Gemini
# (see packages/ai/saathi_ai/translations.py).
SCHEME_INTROS = {
    "udyam": "Udyam registration chhote business ka free sarkari certificate hai. "
             "Isse loan, subsidy aur sarkari kaam milne mein madad milti hai.",
    "mudra": "MUDRA yojana mein chhote business ko bina guarantee ke loan milta hai.",
    "pmegp": "PMEGP mein naya business shuru karne ke loan par sarkar subsidy deti hai.",
    "gst": "GST registration se aap bade dukaandaron aur online bech sakti hain.",
    "fssai": "Khaane ka saaman bechne ke liye FSSAI registration ya licence zaroori hai.",
}
ASK_INTRO = "Main kuch chhote sawaal poochungi, taaki pata chale aap eligible hain ya nahi. Andaza bhi chalega."


def advance_assessment(founder_id: str) -> str:
    """Assess the current profile and ask the next question."""

    state = get_state(founder_id)

    scheme_id = state.data.get("scheme_id")

    if not scheme_id:
        clear_state(founder_id)

        return (
            "Kripya scheme ka naam "
            "dobara bhejein."
        )

    profile = build_profile(state.data)

    assessment = assess_scheme(
        scheme_id,
        profile,
    )

    if (
        assessment.status == "ask_question"
        and assessment.question is not None
    ):
        update_state(
            founder_id,
            flow="scheme",
            step="eligibility_question",
            current_field=assessment.question.field,
        )

        return (
            assessment.reply
            + "\n\nBand karne ke liye cancel likhein."
        )

    # Assessment completed or requires manual review.
    clear_state(founder_id)

    return assessment.reply


def start_scheme_flow(
    founder_id: str,
    scheme_id: str,
) -> str:
    """Start a new scheme-specific assessment."""

    clear_state(founder_id)

    update_state(
        founder_id,
        flow="scheme",
        step="assessment",
        scheme_id=scheme_id,
    )

    reply = advance_assessment(founder_id)

    if get_state(founder_id).step != "eligibility_question":
        return reply

    intro = SCHEME_INTROS.get(scheme_id)
    return "\n\n".join(p for p in (intro, ASK_INTRO, reply) if p)


def show_scheme_options(
    founder_id: str,
    scheme_ids: list[str],
) -> str:
    """Allow the founder to select a scheme."""

    clear_state(founder_id)

    update_state(
        founder_id,
        flow="scheme",
        step="select_scheme",
        scheme_options=scheme_ids,
    )

    options = "\n".join(
        f"{index + 1}. {SCHEME_NAMES[sid]}"
        for index, sid in enumerate(scheme_ids)
    )

    return (
        "Aap kis scheme ke baare mein "
        "pehle jaanna chahte hain?\n\n"
        + options
        + "\n\nBand karne ke liye cancel likhein."
    )


def start_general_discovery(
    founder_id: str,
) -> str:
    """Show only available verified schemes."""

    available = [
        scheme_id
        for scheme_id in SCHEME_NAMES
        if get_verified_scheme(scheme_id) is not None
    ]

    if not available:
        clear_state(founder_id)

        return (
            "Abhi verified scheme information "
            "available nahi hai. Kripya baad mein "
            "dobara try karein."
        )

    return show_scheme_options(
        founder_id,
        available,
    )

def detect_guidance_mode(text: str) -> Optional[str]:

    text = text.strip().casefold()

    document_keywords = (
        "document",
        "documents",
        "checklist",
        "papers",
        "kagaz",
        "दस्तावेज",
        "कागज",
    )

    application_keywords = (
        "apply",
        "application",
        "process",
        "steps",
        "kaise kare",
        "आवेदन",
    )

    wants_documents = any(
        word in text for word in document_keywords
    )

    wants_application = any(
        word in text for word in application_keywords
    )

    if wants_documents and wants_application:
        return "all"

    if wants_documents:
        return "documents"

    if wants_application:
        return "application"

    return None

def handle_scheme_flow(
    founder_id: str,
    text: str,
) -> Optional[str]:
    """Handle an incoming scheme conversation message."""

    answer = text.strip().casefold()

    state = get_state(founder_id)

    # Cancel an active scheme conversation.
    if answer in {"cancel", "stop", "exit"}:

        if state.flow == "scheme":
            clear_state(founder_id)

            return (
                "Scheme conversation band "
                "kar di gayi hai."
            )

        return None

    # Do not interfere with other services.
    if state.flow not in {"idle", "scheme"}:
        return None

    # Completed payments belong to the transaction handler.
    if is_expense_intent(text):
        return None

    scheme_ids = detect_scheme_ids(text)

    guidance_mode = detect_guidance_mode(text)

    if (
        state.flow == "idle"
        and len(scheme_ids) == 1
        and guidance_mode is not None
    ):
        guidance = get_scheme_guidance(
            scheme_id=scheme_ids[0],
            mode=guidance_mode,
        )

        return guidance.reply

    # Start a new conversation.
    if state.flow == "idle":

        if len(scheme_ids) > 1:
            return show_scheme_options(
                founder_id,
                scheme_ids,
            )

        if len(scheme_ids) == 1:
            return start_scheme_flow(
                founder_id,
                scheme_ids[0],
            )

        if is_scheme_intent(text):
            return start_general_discovery(
                founder_id
            )

        return None

    # Handle selection from a list of schemes.
    if state.step == "select_scheme":

        options = state.data.get(
            "scheme_options", []
        )

        if len(scheme_ids) == 1:
            selected = scheme_ids[0]

            if selected in options:
                return start_scheme_flow(
                    founder_id,
                    selected,
                )

        if (
            answer.isascii()
            and answer.isdigit()
            and len(answer) <= 3
        ):
            index = int(answer) - 1

            if 0 <= index < len(options):
                return start_scheme_flow(
                    founder_id,
                    options[index],
                )

        return (
            "Kripya valid scheme number "
            "select karein."
        )

    # Process a dynamic eligibility answer.
    if state.step == "eligibility_question":

        # Explicitly switch schemes using a command.
        if answer.startswith("switch "):
            requested = detect_scheme_ids(
                answer[7:]
            )

            if len(requested) == 1:
                return start_scheme_flow(
                    founder_id,
                    requested[0],
                )

            return (
                "Kripya switch ke baad "
                "ek scheme ka naam likhein."
            )

        field = state.data.get("current_field")

        if not field:
            clear_state(founder_id)

            return (
                "Kripya apna scheme-related "
                "sawal dobara bhejein."
            )

        try:
            value = parse_answer(
                field,
                text,
            )

        except ValueError:
            return get_invalid_answer_reply(
                field
            )

        update_state(
            founder_id,
            **{field: value},
        )

        return advance_assessment(founder_id)

    clear_state(founder_id)

    return (
        "Kripya apna scheme-related "
        "sawal dobara bhejein."
    )
