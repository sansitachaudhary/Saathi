import logging

from fastapi import (
    APIRouter,
    Request,
    Response,
    BackgroundTasks,
    HTTPException,
    Query,
)

from app.config import settings
from app.whatsapp.parser import parse_webhook
from app.whatsapp.security import verify_signature
from app.services.router import handle_message

from packages.db.whatsapp_inbox import (
    claim_message,
    mark_processed,
    mark_failed,
)

router = APIRouter()
log = logging.getLogger("saathi.webhook")


@router.get("/webhook")
def verify(
    mode: str = Query(alias="hub.mode"),
    token: str = Query(alias="hub.verify_token"),
    challenge: str = Query(alias="hub.challenge"),
):
    if mode == "subscribe" and token == settings.whatsapp_verify_token:
        return Response(content=challenge, media_type="text/plain")

    raise HTTPException(status_code=403)


async def process_message(msg):
    """Process a claimed message and persist its final status."""
    try:
        await handle_message(msg, raise_errors=True)
        mark_processed(msg.message_id)

    except Exception as exc:
        log.exception("WhatsApp message processing failed: %s", msg.message_id)

        try:
            mark_failed(msg.message_id, str(exc))
        except Exception:
            log.exception("Could not update failed message status")


@router.post("/webhook")
async def receive(request: Request, background: BackgroundTasks):
    raw = await request.body()

    if not verify_signature(
        raw,
        request.headers.get("X-Hub-Signature-256"),
    ):
        raise HTTPException(status_code=401)

    payload = await request.json()

    for msg in parse_webhook(payload):
        try:
            claimed = claim_message(
                msg.message_id,
                msg.wa_id,
                payload,
)
        except Exception:
            log.exception("Could not claim WhatsApp message")
            raise HTTPException(
                status_code=503,
                detail="Message processing temporarily unavailable",
            )

        if claimed:
            background.add_task(process_message, msg)

    return {"status": "ok"}