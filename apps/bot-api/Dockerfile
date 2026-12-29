FROM python:3.12-slim

WORKDIR /saathi

COPY packages/schemes-kb ./packages/schemes-kb
COPY apps/bot-api/requirements.txt ./apps/bot-api/requirements.txt

WORKDIR /saathi/apps/bot-api

RUN pip install --no-cache-dir -r requirements.txt

COPY apps/bot-api/app ./app

ENV DRY_RUN=true

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]