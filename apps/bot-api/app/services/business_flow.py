"""Business-in-a-Box conversation: four questions, a written plan, then break-even from
her own numbers. Follows docs/conversation-flows/02-business-in-a-box.md."""
from dataclasses import dataclass
from typing import Optional

from app.services import interfaces as ai
from app.services.conversation_state import clear_state, get_state, update_state
from app.services.mentor_flow import is_mentor_intent

QUESTIONS = {
    "idea": "आप क्या बनाना या बेचना चाहती हैं?",
    "place": "किस गाँव या शहर में?",
    "money": "शुरू करने के लिए आपके पास कितने पैसे हैं?",
    "skills": "आपको कौन सा काम आता है, और कौन सा सामान पहले से है?",
}
STEPS = list(QUESTIONS)

ASK_STARTUP = "शुरू का सामान खरीदने में कुल कितने रुपये लगेंगे? पूछकर भी बता सकती हैं।"
ASK_UNIT_COST = "एक चीज़ या पैकेट बनाने में कितने रुपये लगेंगे?"
ASK_AGAIN = "सिर्फ़ एक रकम बताइए, जैसे 500। बंद करने के लिए cancel लिखिए।"
CANCEL = {"cancel", "stop", "exit", "band karo", "बंद", "बंद करो"}
DONT_KNOW = ("pata nahi", "pata nahin", "nahi pata", "पता नहीं", "नहीं पता", "मालूम नहीं", "maloom nahi")


@dataclass(frozen=True)
class BusinessReply:
    say: str                    # short, also sent as voice
    plan: Optional[str] = None  # long, sent as text only, before `say`


def start_business_flow(founder_id: str, idea: str = "") -> BusinessReply:
    clear_state(founder_id)
    step = "place" if idea else "idea"
    update_state(founder_id, flow="business", step=step, idea=idea)
    return BusinessReply(QUESTIONS[step])


async def handle_business_flow(founder_id: str, text: str) -> Optional[BusinessReply]:
    """The next reply, or None if this message belongs to another flow."""
    state = get_state(founder_id)
    if state.flow != "business":
        return None

    answer = " ".join(text.split())
    plain = answer.casefold().strip(" .!।")

    if plain in CANCEL:
        clear_state(founder_id)
        return BusinessReply("ठीक है, प्लान यहीं रोक दिया। जब मन हो फिर बताइए।")
    if is_mentor_intent(answer):
        clear_state(founder_id)
        return None  # the mentor flow answers this message

    if state.step in QUESTIONS:
        return await _question_answered(founder_id, state, answer)
    return _number_answered(founder_id, state, plain)


async def _question_answered(founder_id: str, state, answer: str) -> BusinessReply:
    if not answer:
        return BusinessReply(QUESTIONS[state.step])

    if state.step != "skills":
        following = STEPS[STEPS.index(state.step) + 1]
        update_state(founder_id, step=following, **{state.step: answer})
        return BusinessReply(QUESTIONS[following])

    result = await ai.make_business_plan(
        state.data["idea"], state.data["place"], state.data["money"], answer)
    if result is None:
        # The step is unchanged, so sending the answer again retries.
        return BusinessReply(ai.BUSY_REPLY)

    plan, first_task = result
    update_state(founder_id, step="startup_cost", first_task=first_task)
    return BusinessReply(f"पूरा प्लान मैंने लिख भेजा है। {ASK_STARTUP}", plan=plan)


def _number_answered(founder_id: str, state, plain: str) -> BusinessReply:
    from saathi_ai import break_even, parse_number

    tomorrow = f"कल का काम: {state.data['first_task']}"
    if any(words in plain for words in DONT_KNOW):
        clear_state(founder_id)
        return BusinessReply(f"कोई बात नहीं, भाव पता करके बताइए। {tomorrow}")

    number = parse_number(plain)
    if number is None or (number <= 0 and state.step == "unit_price"):
        return BusinessReply(ASK_AGAIN)

    if state.step == "startup_cost":
        update_state(founder_id, step="unit_cost", startup=number)
        budget = parse_number(state.data["money"])
        warning = "ये आपके पैसों से ज़्यादा है, इसलिए कम सामान से शुरू कीजिए। " if budget and number > budget else ""
        return BusinessReply(warning + ASK_UNIT_COST)

    if state.step == "unit_cost":
        update_state(founder_id, step="unit_price", unit_cost=number)
        return BusinessReply(f"दाम {number:g} रुपये से ऊपर रखना होगा। आप एक कितने में बेचेंगी?")

    units = break_even(state.data["startup"], state.data["unit_cost"], number)
    if units is None:
        return BusinessReply(
            f"इस दाम पर कुछ नहीं बचेगा, लागत ही {state.data['unit_cost']:g} रुपये है। इससे ऊपर का दाम बताइए।")
    clear_state(founder_id)
    return BusinessReply(f"अनुमान है कि {units} बिकने पर शुरू का खर्च निकल आएगा। {tomorrow}")
