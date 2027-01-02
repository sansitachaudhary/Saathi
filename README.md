# Saathi Bot API

WhatsApp webhook and message router for Saathi.

## Run locally (Windows PowerShell)
```
cd apps\bot-api
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy ..\..\.env.example .env
python -m uvicorn app.main:app --reload --port 8000
```

## Simulate WhatsApp messages (no WhatsApp needed)
```
python scripts\simulate.py text "aaj 40 packet bike"
python scripts\simulate.py audio
```
Outgoing messages are logged as `[DRY RUN]` while `DRY_RUN=true`.

## Test
```
python -m pytest -v
```

## Plug-in point for other roles
`app/services/router.py` → `handle_message(msg: IncomingMessage)`
- Role 2 (AI/voice): replace the audio TODO with transcribe + extraction
- Role 3 (data): call ledger functions after extraction
- Role 4 (knowledge): scheme and mentor flows

## Going live (later)
Set `DRY_RUN=false`, fill the WhatsApp values in `.env`, expose the server with ngrok,
and register `https://<ngrok-url>/webhook` in the Meta developer console.