FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /saathi

COPY packages/schemes-kb ./packages/schemes-kb
COPY packages/ai ./packages/ai
COPY packages/speech ./packages/speech
COPY apps/bot-api/requirements.txt ./apps/bot-api/requirements.txt

WORKDIR /saathi/apps/bot-api

RUN pip install --no-cache-dir -r requirements.txt ../../packages/ai ../../packages/speech

COPY packages/db /saathi/packages/db
COPY packages/pdf /saathi/packages/pdf
COPY apps/bot-api/app ./app

ENV PYTHONPATH=/saathi
ENV DRY_RUN=true

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]