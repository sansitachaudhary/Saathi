import logging

from fastapi import FastAPI

from app.api import (
    demo,
    health,
    webhook,
    mentor,
    mentor_dashboard,
)


logging.basicConfig(level=logging.INFO)


app = FastAPI(
    title="Saathi Bot API"
)


app.include_router(health.router)
app.include_router(webhook.router)
app.include_router(mentor.router)
app.include_router(mentor_dashboard.router)
app.include_router(demo.router)
