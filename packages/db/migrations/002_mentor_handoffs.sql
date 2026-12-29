
-- SAATHI: Mentor Handoff
-- Migration: 002_mentor_handoffs.sql

CREATE TABLE public.mentor_handoffs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    founder_id UUID NOT NULL
        REFERENCES public.founders(id)
        ON DELETE RESTRICT,

    founder_first_name TEXT NOT NULL,
    business TEXT NOT NULL,
    location TEXT NOT NULL,
    need TEXT NOT NULL,

    ledger_highlights TEXT[] NOT NULL
        DEFAULT '{}',

    consent_given BOOLEAN NOT NULL
        CHECK (consent_given = TRUE),

    ledger_consent BOOLEAN NOT NULL
        DEFAULT FALSE,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (
            status IN (
                'pending',
                'accepted',
                'declined',
                'done',
                'withdrawn'
            )
        ),

    mentor_id UUID
        REFERENCES auth.users(id)
        ON DELETE SET NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT ledger_requires_consent
        CHECK (
            ledger_consent = TRUE
            OR cardinality(ledger_highlights) = 0
        )
);

-- Indexes

CREATE INDEX idx_handoffs_founder
ON public.mentor_handoffs(founder_id);

CREATE INDEX idx_handoffs_mentor
ON public.mentor_handoffs(mentor_id);

CREATE INDEX idx_handoffs_status
ON public.mentor_handoffs(status);

-- Row-level security

ALTER TABLE public.mentor_handoffs
ENABLE ROW LEVEL SECURITY;

-- Founders can view their own requests.

CREATE POLICY "Founders view own handoffs"
ON public.mentor_handoffs
FOR SELECT TO authenticated
USING (founder_id = auth.uid());

-- Mentors can only view assigned,
-- non-withdrawn handoffs.

CREATE POLICY "Mentors view assigned handoffs"
ON public.mentor_handoffs
FOR SELECT TO authenticated
USING (
    mentor_id = auth.uid()
    AND status <> 'withdrawn'
);

-- Creation, assignment and status updates
-- must use an authorized backend service.
-- No direct client write policies are granted.
