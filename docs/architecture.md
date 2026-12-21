# Saathi Architecture

Saathi is an AI co-founder on WhatsApp for first-time Indian entrepreneurs.
A founder sends a voice note; Saathi logs it, advises her, finds schemes, and
connects her to a human mentor.

## Components

| Part | Folder | Owner |
|---|---|---|
| WhatsApp webhook, message router | `apps/bot-api` | Role 1 |
| Voice and AI (STT, extraction, TTS) | `packages/ai`, `packages/speech` | Role 2 |
| Database, ledger, PDF generation | `packages/db`, `packages/pdf` | Role 3 |
| Scheme knowledge base | `packages/schemes-kb` | Role 4 |
| Mentor/admin dashboard | `client-dashboard` | Role 4 |
| Conversation flows, specs | `docs` | Role 4 |

## Main loop

```
Founder (WhatsApp voice note)
   -> WhatsApp Cloud API
   -> apps/bot-api  POST /webhook        (dedup, parse)
   -> services/router.handle_message
        -> transcribe(audio)             [Role 2]
        -> extract_transaction(text)     [Role 2]
        -> add_transaction(tx)           [Role 3]
        -> reply text (and later voice)  [Role 2 TTS]
   -> WhatsApp Cloud API
   -> Founder
```

## The four product parts and where they live

1. Business-in-a-Box: AI prompts (Role 2), local price data, conversation flow 02.
2. Digital Khata and Coach: transcribe, extract, ledger (Roles 2 and 3), flow 03.
3. Scheme Navigator: `schemes_kb.match_schemes` (Role 4), PDF generation (Role 3), flow 04.
4. Network Layer: `handoffs` table (Role 3), dashboard (Role 4), flow 05.

## Interfaces between roles

Stub functions live in `apps/bot-api/app/services/interfaces.py`:

- `transcribe(audio, mime_type) -> text`
- `extract_transaction(text, founder_id) -> Transaction`
- `synthesize(text, language) -> audio bytes`
- `add_transaction(tx)`

Scheme lookups: `from schemes_kb import match_schemes, search, get_scheme`.
Only schemes with `status: verified` are returned to the bot.

## Data

Main tables: `founders`, `businesses`, `transactions`, `schemes` (served from
YAML, not the database), `handoffs`, `messages`.
A transaction has: founder_id, type (sale or expense), item, quantity, amount,
date, confidence.

## Privacy and consent rules

- A founder's ledger is shared with a mentor only if `consent_given` is true.
- Mentors see only handoffs assigned to them (enforced by database row-level
  security, not only in the UI).
- No payments or cash flow through the app between founders and mentors.
- Voice notes are processed and not stored longer than needed (decide
  retention with the team).

## Environments

- Local: `DRY_RUN=true`, no WhatsApp needed. Use `scripts/simulate.py`.
- Live: Meta test number, then a deployed host. Not set up yet.

## Open decisions

- Languages for the first demo (Hindi only, or Hindi plus one more)
- Hosting for bot-api and dashboard
- Voice note retention period
- Which three founders or personas we demo with