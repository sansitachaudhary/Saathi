# saathi-ai

Role 2. Turns a founder's message ("aaj 40 packet bike 10 ka ek") into structured
ledger entries with Google Gemini (free tier), then builds the Hindi read-back in code so the numbers
she hears are exactly the numbers saved.

## Install and test (Windows PowerShell)
```
cd packages\ai
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
python -m pytest -v            # offline, no credentials needed
```

## Run the real-model eval (free tier)
Get a free key at aistudio.google.com (Get API key). Put `GEMINI_API_KEY=...` in
`apps\bot-api\.env` (git-ignored; the live tests read it), or set it in the shell.
```
python -m pytest -m live -v
```
The cases are in `tests/examples.yaml`. Add every phrase that ever goes wrong.

## Use
```python
from saathi_ai import extract, readback

ex = await extract("aaj 40 packet bike", last_readback=None)
ex.intent            # "transaction" | "confirm_yes" | "confirm_no" | "question" | "handoff" | "other"
ex.transactions      # list of ExtractedTransaction (type, item, quantity, unit_price, amount, date, ...)
readback(ex)         # "एक पैकेट कितने का बिका?"
```

Model: `gemini-3.5-flash-lite` (free tier; override with `GEMINI_MODEL`), JSON output
constrained to the Pydantic schema, temperature 0. `ExtractionError` is raised on
API errors (including free-tier rate limits, 429), blocked or malformed output.
Overloads (5xx), dropped connections and calls over 10 seconds are tried up to 3 times.
The bot then asks her to send the message again later.

For follow-ups ("10 rupaye", "nahi, 14 packet"), pass
`last_readback=conversation_context(previous_extraction, previous_reply)`.

Privacy: on Gemini's free tier, Google may use requests to improve its products.
Fine for testing with made-up phrases; use a paid key before real founders' data.
