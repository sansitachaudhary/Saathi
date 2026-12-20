from typing import Optional
from pydantic import BaseModel

class Transaction(BaseModel):
    founder_id: str
    type: str                 # "sale" or "expense"
    item: Optional[str] = None
    quantity: Optional[float] = None
    amount: Optional[float] = None
    date: Optional[str] = None
    confidence: float = 0.0

# Role 2 implements these
async def transcribe(audio: bytes, mime_type: str) -> str:
    return "aaj 40 packet bike"  # stub

async def extract_transaction(text: str, founder_id: str) -> Transaction:
    return Transaction(founder_id=founder_id, type="sale",
                       item="packet", quantity=40, confidence=0.5)  # stub

async def synthesize(text: str, language: str = "hi") -> bytes:
    return b"fake-ogg"  # stub

# Role 3 implements this
async def add_transaction(tx: Transaction) -> None:
    pass  # stub