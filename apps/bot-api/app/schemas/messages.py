from pydantic import BaseModel
from typing import Literal, Optional

class IncomingMessage(BaseModel):
    wa_id: str                      # sender's phone number
    message_id: str
    type: Literal["text", "audio", "image", "other"]
    text: Optional[str] = None
    media_id: Optional[str] = None  # for audio / image
    mime_type: Optional[str] = None
    timestamp: Optional[str] = None