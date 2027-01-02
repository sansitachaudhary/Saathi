"""Demo Mode: the web chat talks to the same bot as WhatsApp.

Replies are returned as JSON and nothing is sent to Meta, even with DRY_RUN=false.
The endpoint is off until DEMO_API_KEY is set.
"""
import hmac
import re
from typing import Literal, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from app.config import settings
from app.schemas.messages import IncomingMessage
from app.services import interfaces as ai
from app.services.router import handle_message
from app.whatsapp.client import capture_replies


def require_demo_key(x_demo_key: str = Header(default="")) -> None:
    if not settings.demo_api_key:
        raise HTTPException(status_code=404, detail="Not found")
    if not hmac.compare_digest(x_demo_key.encode(), settings.demo_api_key.encode()):
        raise HTTPException(status_code=403, detail="Wrong demo key")


router = APIRouter(prefix="/api/demo", tags=["Demo"], dependencies=[Depends(require_demo_key)])


class DemoMessage(BaseModel):
    session_id: str = Field(pattern=r"^[A-Za-z0-9_-]{8,64}$")
    message: str = Field(max_length=500, pattern=r"\S")
    language: Optional[Literal["hi", "en", "hinglish"]] = None  # none = as written


class DemoReply(BaseModel):
    text: str
    buttons: Optional[list[str]] = None


class DemoResponse(BaseModel):
    success: bool
    replies: list[DemoReply]


@router.post("/message", response_model=DemoResponse, response_model_exclude_none=True)
async def demo_message(body: DemoMessage) -> DemoResponse:
    with capture_replies() as sent:
        await handle_message(IncomingMessage(
            # The prefix stops a visitor from passing a real founder's phone number.
            wa_id=ai.DEMO_PREFIX + body.session_id,
            message_id=f"demo-{uuid4()}",
            type="text",
            text=body.message.strip(),
        ))
    sent = [m for m in sent if m.get("body")]
    texts = [m["body"] for m in sent]
    if body.language:
        texts = await ai.in_language(texts, body.language)
    replies = [
        # *bold* is WhatsApp formatting; a web page would show the stars.
        DemoReply(text=re.sub(r"\*([^*\n]+)\*", r"\1", text), buttons=m.get("buttons"))
        for m, text in zip(sent, texts)
    ]
    return DemoResponse(success=bool(replies), replies=replies)
