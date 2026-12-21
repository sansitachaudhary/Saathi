"""Turn one founder message (typed or transcribed) into structured ledger entries.

Uses Google Gemini on its free tier. Note: on the free tier Google may use
requests to improve its products; switch to a paid key before real founders' data.
"""
import logging
import os
from datetime import date as Date
from typing import Optional

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import ValidationError

from saathi_ai.models import Extraction

log = logging.getLogger("saathi.ai")

# Free-tier model; override with GEMINI_MODEL if Google renames or retires it.
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.6-flash")

SYSTEM_PROMPT = """\
You read short WhatsApp messages from first-time micro-entrepreneurs in India \
(often women running home units: papad, pickles, tailoring, tiffin, kirana) and turn \
them into entries for their digital khata (ledger). The text is usually Hindi or \
Hinglish in Roman or Devanagari script, sometimes another Indian language, and is \
often a speech-to-text transcript, so expect spelling noise.

A bank will later read this ledger as proof of her business, so accuracy matters \
more than completeness: never invent a price, quantity or amount she did not say. \
If something essential is missing, leave the field empty and set needs_clarification.

How to read her words:
- Sale words: bika, bike, biki, becha, beche, bechi, sold, order gaya, de diya (to a customer for money).
- Expense words: liya, kharida, khareeda, laaye, bhara (bill), diya (rent, wages, to a supplier), kharcha, payment kiya.
- Number words: ek 1, do 2, teen 3, chaar 4, paanch 5, das 10, bees 20, pachaas 50, \
sau 100, dedh 1.5, dhai/dhaai 2.5, sawa = +0.25 (sawa sau 125), paune = -0.25 (paune do 1.75), \
hazaar 1000. "500 ka" / "500 rupaye" / "₹500" is an amount in rupees. "10 ka ek" / "10 rupaye wala" is a unit price.
- If quantity and unit price are both given, amount = quantity x unit_price.
- If only a total is given for an expense ("atta 500 ka liya"), that is the amount; quantity stays empty.
- Dates: use the 'today' date you are given. "kal" in a past-tense message means yesterday, \
"parson" means two days ago. No day mentioned means today.
- Several entries in one message ("40 packet bike aur 2 kilo masala liya") become separate transactions.

Intent:
- transaction: she is reporting a sale or expense.
- confirm_yes: she agrees with a read-back ("haan", "sahi hai", "ji", "theek hai", "ok").
- confirm_no: she says the read-back was wrong ("nahi", "galat", "nahi 14 packet"). \
If she gives the corrected value, also return the corrected transaction(s).
- handoff: she wants to talk to a real person ("kisi se baat karni hai", "mentor", "insaan se").
- question: she asks Saathi something about her business, prices, schemes or loans.
- other: greetings, thanks, complaints, or anything not covered.
For any intent other than transaction or confirm_no, return no transactions.

Field style: item in Roman script, lowercase, singular ("packet", "atta", "gas cylinder"); \
item_hi is the same item in Devanagari for reading back ("पैकेट", "आटा", "गैस सिलेंडर"). \
confidence below 0.6 means you had to guess something."""


class ExtractionError(Exception):
    """The model could not return a usable extraction (API failure, rate limit, blocked, bad JSON)."""


_client: Optional[genai.Client] = None


def _default_client(api_key: Optional[str] = None) -> genai.Client:
    # With no api_key, reads GEMINI_API_KEY (or GOOGLE_API_KEY) from the environment.
    global _client
    if _client is None:
        _client = genai.Client(api_key=api_key) if api_key else genai.Client()
    return _client


def build_user_message(text: str, today: Date, last_readback: Optional[str] = None) -> str:
    parts = [f"today: {today.isoformat()}"]
    if last_readback:
        # Lets the model resolve "haan" / "nahi, 14" against what Saathi just said.
        parts.append(f"Saathi's previous read-back: {last_readback}")
    parts.append(f"<message>\n{text}\n</message>")
    return "\n".join(parts)


def generation_config() -> types.GenerateContentConfig:
    return types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        response_mime_type="application/json",
        response_json_schema=Extraction.model_json_schema(),
        temperature=0,
    )


async def extract(
    text: str,
    *,
    today: Optional[Date] = None,
    last_readback: Optional[str] = None,
    client: Optional[genai.Client] = None,
    api_key: Optional[str] = None,
) -> Extraction:
    """Extract intent and transactions from one message. Raises ExtractionError on failure."""
    client = client or _default_client(api_key)
    today = today or Date.today()
    try:
        response = await client.aio.models.generate_content(
            model=MODEL,
            contents=build_user_message(text, today, last_readback),
            config=generation_config(),
        )
    except genai_errors.APIError as e:
        # 429 = free-tier rate limit; 400 = bad request (e.g. retired model name).
        raise ExtractionError(f"Gemini API error {e.code}: {e.message}") from e

    raw = response.text
    if not raw:
        raise ExtractionError("Gemini returned no text (blocked or empty)")
    try:
        result = Extraction.model_validate_json(raw)
    except ValidationError as e:
        raise ExtractionError("Gemini output did not match the schema") from e

    log.info("extract model=%s intent=%s n_tx=%d", MODEL, result.intent, len(result.transactions))
    return result
