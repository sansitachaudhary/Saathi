ALTER TABLE public.whatsapp_message_inbox
ADD COLUMN IF NOT EXISTS payload JSONB;