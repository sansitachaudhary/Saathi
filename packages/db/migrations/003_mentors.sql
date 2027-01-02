-- SAATHI: Approved mentors
-- Migration: 003_mentors.sql
-- Run after 002_mentor_handoffs.sql.

-- A Supabase login alone is not enough to be a mentor (founders have logins too).
-- Only people listed here, with active = TRUE, can open the mentor dashboard.
-- To add one: create the login in Supabase (Authentication > Users), then run
--   INSERT INTO public.mentors (user_id, full_name)
--   SELECT id, 'Mentor Name' FROM auth.users WHERE email = 'mentor@example.com';

BEGIN;

CREATE TABLE public.mentors (
    user_id UUID PRIMARY KEY
        REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.mentors ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Mentors view own profile"
ON public.mentors
FOR SELECT TO authenticated
USING (user_id = auth.uid());

-- No client write policies: only the backend or an admin changes this table.

-- A mentor who is switched off loses access to assigned requests at once.

DROP POLICY "Mentors view assigned handoffs" ON public.mentor_handoffs;

CREATE POLICY "Mentors view assigned handoffs"
ON public.mentor_handoffs
FOR SELECT TO authenticated
USING (
    mentor_id = auth.uid()
    AND status <> 'withdrawn'
    AND EXISTS (
        SELECT 1 FROM public.mentors AS m
        WHERE m.user_id = auth.uid() AND m.active
    )
);

COMMIT;
