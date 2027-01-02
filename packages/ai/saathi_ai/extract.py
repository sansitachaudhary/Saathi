"""Turn one founder message (typed or transcribed) into structured ledger entries.

Uses Google Gemini on its free tier. Note: on the free tier Google may use
requests to improve its products; switch to a paid key before real founders' data.
"""
import asyncio
import logging
import os
from datetime import date as Date
from typing import Optional, TypeVar

import httpx2
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, ValidationError

from saathi_ai.item_names import name_total_sales, replace_garbled_names
from saathi_ai.models import Extraction
from saathi_ai.replies import keep_item_names

log = logging.getLogger("saathi.ai")

# Free-tier model; override with GEMINI_MODEL if Google renames or retires it.
# gemini-3.6-flash took 10-20+ s per message when tested on 2026-12-30; this one took 1-7 s.
MODEL = os.environ.get("GEMINI_MODEL") or "gemini-3.5-flash-lite"

# Free-tier limits (15 requests a minute) are counted per model, so this one still answers
# when MODEL is used up or overloaded. It took 1-3 s when tested on 2027-01-02.
BACKUP_MODEL = os.environ.get("GEMINI_BACKUP_MODEL") or "gemini-3.1-flash-lite"

# The free tier often returns 503 "high demand" for a moment, so retry briefly.
ATTEMPTS = 3
TIMEOUT_S = 10.0
RETRY_DELAY_S = 1.0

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

Follow-ups: you may be given Saathi's previous message and the entries so far.
- If she answers Saathi's question ("10 rupaye" after "how much did one packet sell for?"), \
intent is transaction: return ALL the entries so far with her answer filled in and the total worked out.
- If she corrects an entry ("nahi, 14 packet"), intent is confirm_no: return ALL the entries so far with \
only the corrected field changed. Keep the unit price and date, and work out the total again.
- If she reports something new instead, ignore the entries so far and return only the new ones.

Intent:
- transaction: she is reporting a sale or expense.
- confirm_yes: she agrees with a read-back ("haan", "sahi hai", "ji", "theek hai", "ok").
- confirm_no: she says the read-back was wrong ("nahi", "galat", "nahi 14 packet"). \
If she gives the corrected value, also return the corrected transaction(s).
- handoff: she wants to talk to a real person ("kisi se baat karni hai", "mentor", "insaan se").
- weekly_report: she asks for her own totals or summary ("is hafte ka hisaab batao", "kitna kamaya").
- start_business: she wants to start a new business or describes an idea for one ("papad ka kaam shuru karna hai"). Put what she wants to make or sell in business_idea, or leave it empty.
- question: she asks Saathi something else about her business, prices, schemes or loans.
- other: greetings, thanks, complaints, or anything not covered.
For any intent other than transaction or confirm_no, return no transactions.

Field style: item in Roman script, lowercase, singular ("packet", "atta", "gas cylinder"), \
or "bikri" for a sale that names no product ("aaj 5000 ki bikri hui"); \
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
        parts.append(f"Saathi's previous message: {last_readback}")
    parts.append(f"<message>\n{text}\n</message>")
    return "\n".join(parts)


def generation_config(system_prompt: str = SYSTEM_PROMPT,
                      schema: type[BaseModel] = Extraction) -> types.GenerateContentConfig:
    return types.GenerateContentConfig(
        system_instruction=system_prompt,
        response_mime_type="application/json",
        response_json_schema=schema.model_json_schema(),
        temperature=0,
    )


async def _generate(client: genai.Client, model: str, contents,
                    config: types.GenerateContentConfig, timeout: float) -> Optional[str]:
    """Call Gemini, retrying overloads, dropped connections and slow responses. The last
    attempt, or the next one after a used-up limit, goes to BACKUP_MODEL."""
    for attempt in range(1, ATTEMPTS + 1):
        if attempt == ATTEMPTS:
            model = BACKUP_MODEL
        try:
            response = await asyncio.wait_for(
                client.aio.models.generate_content(
                    model=model, contents=contents, config=config),
                timeout,
            )
            return response.text
        except genai_errors.APIError as e:
            error = ExtractionError(f"Gemini API error {e.code}: {e.message}")
            if e.code == 429 and model != BACKUP_MODEL:
                log.warning("%s limit used up; trying %s", model, BACKUP_MODEL)
                model = BACKUP_MODEL
                continue
            # Other 4xx are not retried: a bad key or a retired model name.
            if e.code < 500 or attempt == ATTEMPTS:
                raise error from e
        except (asyncio.TimeoutError, httpx2.HTTPError) as e:
            error = ExtractionError(f"Gemini unreachable or too slow ({type(e).__name__})")
            if attempt == ATTEMPTS:
                raise error from e
        log.warning("%s; retrying (%d/%d)", error, attempt, ATTEMPTS)
        await asyncio.sleep(RETRY_DELAY_S * attempt)


T = TypeVar("T", bound=BaseModel)


async def ask_model(
    contents,
    system_prompt: str,
    schema: type[T],
    *,
    client: Optional[genai.Client] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    timeout: Optional[float] = None,
) -> T:
    """One Gemini request answered in the given shape. Raises ExtractionError on failure."""
    raw = await _generate(client or _default_client(api_key), model or MODEL, contents,
                          generation_config(system_prompt, schema), timeout or TIMEOUT_S)
    if not raw:
        raise ExtractionError("Gemini returned no text (blocked or empty)")
    try:
        return schema.model_validate_json(raw)
    except ValidationError as e:
        raise ExtractionError("Gemini output did not match the schema") from e


async def extract(
    text: str,
    *,
    today: Optional[Date] = None,
    last_readback: Optional[str] = None,
    client: Optional[genai.Client] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
) -> Extraction:
    """Extract intent and transactions from one message. Raises ExtractionError on failure.

    For follow-ups, last_readback is conversation_context() from the previous message.
    """
    result = await ask_model(
        build_user_message(text, today or Date.today(), last_readback), SYSTEM_PROMPT, Extraction,
        client=client, api_key=api_key, model=model)

    replace_garbled_names(result, text)
    keep_item_names(result, last_readback)
    name_total_sales(result)

    log.info("extract model=%s intent=%s n_tx=%d", model or MODEL, result.intent, len(result.transactions))
    return result
