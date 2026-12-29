
"""Consent-based mentor handoff service for Saathi."""

from uuid import UUID

from pydantic import BaseModel, Field, StrictBool, model_validator


class HandoffRequest(BaseModel):
    founder_id: UUID

    founder_first_name: str = Field(
        min_length=1, max_length=100
    )
    business: str = Field(
        min_length=1, max_length=200
    )
    location: str = Field(
        min_length=1, max_length=200
    )
    need: str = Field(
        min_length=1, max_length=300
    )

    consent_given: StrictBool
    ledger_consent: StrictBool = False

    ledger_highlights: list[str] = Field(
        default_factory=list,
        max_length=1,
    )

    @model_validator(mode="after")
    def validate_consent(self):
        if not self.consent_given:
            raise ValueError(
                "Explicit founder consent is required."
            )

        if self.ledger_highlights and not self.ledger_consent:
            raise ValueError(
                "Ledger sharing requires separate consent."
            )

        return self


def get_connection():
    """Reuse the shared database connection."""
    from packages.db.connection import (
        get_connection as connect,
    )

    return connect()


def create_handoff(request: HandoffRequest) -> str:
    """Store a consented handoff and return its ID."""

    # Revalidate before writing to the database.
    request = HandoffRequest.model_validate(
        request.model_dump()
    )

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO public.mentor_handoffs (
                    founder_id,
                    founder_first_name,
                    business,
                    location,
                    need,
                    consent_given,
                    ledger_consent,
                    ledger_highlights,
                    status
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, 'pending'
                )
                RETURNING id
                """,
                (
                    request.founder_id,
                    request.founder_first_name,
                    request.business,
                    request.location,
                    request.need,
                    request.consent_given,
                    request.ledger_consent,
                    request.ledger_highlights,
                ),
            )

            row = cur.fetchone()

            if not row:
                raise RuntimeError(
                    "Handoff could not be created."
                )

            handoff_id = str(row[0])

    return handoff_id


def withdraw_handoff(
    handoff_id: UUID,
    founder_id: UUID,
) -> bool:
    """Withdraw a handoff owned by the founder."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE public.mentor_handoffs
                SET status = 'withdrawn',
                    ledger_highlights = '{}',
                    ledger_consent = FALSE,
                    mentor_id = NULL,
                    updated_at = NOW()
                WHERE id = %s
                  AND founder_id = %s
                  AND status <> 'withdrawn'
                RETURNING id
                """,
                (handoff_id, founder_id),
            )

            withdrawn = cur.fetchone() is not None

    return withdrawn
