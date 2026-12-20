# main.py
from fastapi import FastAPI
from app.api import health, webhook
import logging
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Saathi Bot API")
app.include_router(health.router)
app.include_router(webhook.router)