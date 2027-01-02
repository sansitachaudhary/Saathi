# Build from the repo root: docker build -f apps/bot-api/Dockerfile .
FROM python:3.12-slim

WORKDIR /saathi

COPY packages/schemes-kb ./packages/schemes-kb
COPY packages/ai ./packages/ai
COPY packages/speech ./packages/speech
COPY apps/bot-api/requirements.txt ./apps/bot-api/requirements.txt

WORKDIR /saathi/apps/bot-api

RUN pip install --no-cache-dir -r requirements.txt ../../packages/ai ../../packages/speech

COPY packages/db /saathi/packages/db
COPY apps/bot-api/app ./app

# The bot imports packages.db from the repo root.
ENV PYTHONPATH=/saathi
ENV DRY_RUN=true

# Hosts such as Render set PORT. Keep one worker: chats are held in memory.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
