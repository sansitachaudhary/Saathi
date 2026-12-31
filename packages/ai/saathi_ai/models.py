"""Data shapes the model fills in. Kept flat and simple so JSON-schema output accepts them."""
from typing import Literal, Optional

from pydantic import BaseModel, Field

Intent = Literal[
    "transaction",  # a sale or expense to log
    "confirm_yes",  # "haan", "sahi hai" after a read-back
    "confirm_no",   # "nahi", usually with a correction
    "question",     # a business question for Saathi (not a ledger entry)
    "weekly_report",   # "is hafte ka hisaab batao"
    "start_business",  # wants to start something new: "papad ka kaam shuru karna hai"
    "handoff",      # wants to talk to a person ("mujhe kisi se baat karni hai")
    "other",        # greetings, complaints, anything else
]


class ExtractedTransaction(BaseModel):
    type: Literal["sale", "expense"]
    item: str = Field(description="Short item name in Roman script, lowercase, singular: 'packet', 'atta', 'gas cylinder'")
    item_hi: str = Field(description="The same item name in Devanagari for reading back: 'पैकेट', 'आटा'")
    quantity: Optional[float] = Field(None, description="Number of units, if said")
    unit: Optional[str] = Field(None, description="Unit in Roman script if said: 'packet', 'kg', 'litre'")
    unit_price: Optional[float] = Field(None, description="Rupees per unit, only if said or clearly implied")
    amount: Optional[float] = Field(None, description="Total rupees, only if said or quantity x unit_price")
    date: str = Field(description="ISO date YYYY-MM-DD; use the 'today' date given unless she names another day ('kal' = yesterday)")
    confidence: float = Field(description="0 to 1: how sure you are that every field is right")


class Extraction(BaseModel):
    intent: Intent
    transactions: list[ExtractedTransaction] = Field(
        default_factory=list,
        description="Every sale or expense in the message. Empty unless intent is 'transaction' or 'confirm_no' with a correction.",
    )
    needs_clarification: bool = Field(
        description="True if something essential is unclear (no amount and no price, unclear item, garbled text)"
    )
    business_idea: Optional[str] = Field(
        None, description="Only for start_business: what she wants to make or sell, in her words, if she said it")
