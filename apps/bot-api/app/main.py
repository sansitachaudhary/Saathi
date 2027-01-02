import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import (
    demo,
    health,
    webhook,
    mentor,
    mentor_dashboard,
)
from app.services.retry_worker import retry_worker_loop


logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    retry_task = asyncio.create_task(retry_worker_loop())

    logging.info("Saathi WhatsApp retry worker started")

    try:
        yield
    finally:
        retry_task.cancel()

        try:
            await retry_task
        except asyncio.CancelledError:
            pass

        logging.info("Saathi WhatsApp retry worker stopped")


app = FastAPI(
    title="Saathi Bot API",
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(webhook.router)
app.include_router(mentor.router)
app.include_router(mentor_dashboard.router)
app.include_router(demo.router)
