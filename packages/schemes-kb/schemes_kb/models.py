from __future__ import annotations

from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator
class SchemeSource(BaseModel):
    """Official source information for a scheme."""

    url: str
    accessed_on: Optional[date] = None
    verified_by: Optional[str] = None
    proof_file: Optional[str] = None


class Scheme(BaseModel):
    """Structure of a government scheme."""

    id: str
    name: str
    category: str
    summary_simple: str

    eligibility: list[str] = Field(default_factory=list)
    documents_required: list[str] = Field(default_factory=list)
    benefits: list[str] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)

    source: SchemeSource

    status: Literal["draft", "verified"] = "draft"
    last_reviewed: Optional[date] = None

    @model_validator(mode="after")
    def validate_verification(self):
        if self.status == "verified":
            if not all([
                self.source.verified_by,
                self.source.accessed_on,
                self.source.proof_file,
                self.last_reviewed,
            ]):
                raise ValueError(
                    "Verified schemes require complete "
                    "source and review information."
                )

        return self



class FounderProfile(BaseModel):
    """Basic information about an entrepreneur."""

    # Personal information
    age: Optional[int] = Field(default=None, ge=0)
    gender: Optional[str] = None
    state: Optional[str] = None
    location_type: Optional[Literal["urban", "rural"]] = None
    education_level: Optional[int] = Field(default=None, ge=0)
    social_category: Optional[str] = None

    # Business information
    business_type: Optional[str] = None
    business_structure: Optional[str] = None
    is_new_business: Optional[bool] = None

    # Financial information (amounts in INR)
    project_cost: Optional[float] = Field(default=None, ge=0)
    annual_turnover: Optional[float] = Field(default=None, ge=0)
    investment_amount: Optional[float] = Field(default=None, ge=0)
    loan_amount: Optional[float] = Field(default=None, gt=0)

    # Government registrations
    has_udyam: Optional[bool] = None
    has_gst: Optional[bool] = None
    has_fssai: Optional[bool] = None

    # Scheme-specific information
    has_received_subsidy: Optional[bool] = None
    has_repaid_tarun: Optional[bool] = None
    is_food_business: Optional[bool] = None

    supply_type: Optional[Literal[
        "goods", "services", "both"
    ]] = None