-- SAATHI: WhatsApp message inbox
-- Migration: 003_whatsapp_message_inbox.sql

CREATE TABLE IF NOT EXISTS public.whatsapp_message_inbox (
    message_id TEXT PRIMARY KEY,
    wa_id TEXT NOT NULL,
    payload JSONB NOT NULL,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (
            status IN (
                'pending',
                'processing',
                'processed',
                'failed'
            )
        ),

    attempts INTEGER NOT NULL DEFAULT 0
        CHECK (attempts >= 0),

    last_error TEXT,
    next_retry_at TIMESTAMPTZ DEFAULT NOW(),
    locked_until TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_whatsapp_inbox_retry
ON public.whatsapp_message_inbox(status, next_retry_at);

CREATE INDEX IF NOT EXISTS idx_whatsapp_inbox_wa_id
ON public.whatsapp_message_inbox(wa_id);