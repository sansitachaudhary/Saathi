# main.py
from fastapi import FastAPI
from app.api import health, webhook

app = FastAPI(title="Saathi Bot API")
app.include_router(health.router)
app.include_router(webhook.router)