from fastapi import APIRouter, Request, Response, BackgroundTasks, HTTPException, Query
from app.config import settings
from app.whatsapp.parser import parse_webhook
from app.whatsapp.security import verify_signature
from app.services.router import handle_message
from app.services.dedup import is_duplicate

router = APIRouter()

@router.get("/webhook")
def verify(
    mode: str = Query(alias="hub.mode"),
    token: str = Query(alias="hub.verify_token"),
    challenge: str = Query(alias="hub.challenge"),
):
    if mode == "subscribe" and token == settings.whatsapp_verify_token:
        return Response(content=challenge, media_type="text/plain")
    raise HTTPException(status_code=403)

@router.post("/webhook")
async def receive(request: Request, background: BackgroundTasks):
    raw = await request.body()
    if not verify_signature(raw, request.headers.get("X-Hub-Signature-256")):
        raise HTTPException(status_code=401)
    payload = await request.json()
    for msg in parse_webhook(payload):
        if is_duplicate(msg.message_id):
            continue
        background.add_task(handle_message, msg)
    return {"status": "ok"}  # reply fast; WhatsApp retries on slow responses