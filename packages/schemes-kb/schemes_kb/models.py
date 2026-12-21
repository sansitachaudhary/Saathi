
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class SchemeSource(BaseModel):
    """Official source information for a scheme."""

    url: str
    accessed_on: date | None = None
    verified_by: str | None = None
    proof_file: str | None = None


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
    last_reviewed: date | None = None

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
    age: int | None = Field(default=None, ge=0)
    gender: str | None = None
    state: str | None = None
    location_type: Literal["urban", "rural"] | None = None
    education_level: int | None = Field(default=None, ge=0)
    social_category: str | None = None

    # Business information
    business_type: str | None = None
    business_structure: str | None = None
    is_new_business: bool | None = None

    # Financial information (amounts in INR)
    project_cost: float | None = Field(default=None, ge=0)
    annual_turnover: float | None = Field(default=None, ge=0)
    investment_amount: float | None = Field(default=None, ge=0)
    loan_amount: float | None = Field(default=None, gt=0)

    # Government registrations
    has_udyam: bool | None = None
    has_gst: bool | None = None
    has_fssai: bool | None = None

    # Scheme-specific information
    has_received_subsidy: bool | None = None
    has_repaid_tarun: bool | None = None
    is_food_business: bool | None = None

    supply_type: Literal[
        "goods", "services", "both"
    ] | None = None
