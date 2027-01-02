FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /saathi

COPY packages/ ./packages/

COPY apps/bot-api/requirements.txt ./apps/bot-api/requirements.txt

RUN pip install --no-cache-dir \
    -r apps/bot-api/requirements.txt \
    ./packages/schemes-kb \
    ./packages/ai \
    ./packages/speech

COPY apps/bot-api/app/ ./apps/bot-api/app/

WORKDIR /saathi/apps/bot-api

ENV PYTHONPATH=/saathi
ENV APP_ENV=production
ENV DRY_RUN=true
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
