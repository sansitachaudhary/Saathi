from packages.db.connection import get_connection
import json

def claim_message(
    message_id: str,
    wa_id: str,
    payload: dict,
) -> bool:
    """Atomically claim a new or retryable WhatsApp message."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO public.whatsapp_message_inbox
                    (message_id, wa_id, payload, status, attempts, locked_until)
                VALUES (%s, %s, %s, 'processing', 1, NOW() + INTERVAL '5 minutes')
                ON CONFLICT (message_id) DO UPDATE
                SET status = 'processing',
                    attempts = public.whatsapp_message_inbox.attempts + 1,
                    locked_until = NOW() + INTERVAL '5 minutes',
                    updated_at = NOW(),
                    last_error = NULL
                WHERE
                    public.whatsapp_message_inbox.status IN ('pending', 'failed')
                    OR (
                        public.whatsapp_message_inbox.status = 'processing'
                        AND public.whatsapp_message_inbox.locked_until < NOW()
                    )
                RETURNING message_id
                """,
                (message_id, wa_id, json.dumps(payload)),
            )
            return cur.fetchone() is not None


def mark_processed(message_id: str) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE public.whatsapp_message_inbox
                SET status = 'processed',
                    processed_at = NOW(),
                    updated_at = NOW(),
                    locked_until = NULL,
                    last_error = NULL
                WHERE message_id = %s
                """,
                (message_id,),
            )


def mark_failed(message_id: str, error: str) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE public.whatsapp_message_inbox
                SET status = 'failed',
                    last_error = %s,
                    next_retry_at = CASE
                        WHEN attempts >= 5 THEN NULL
                        ELSE NOW() + (
                            LEAST(30 * POWER(2, attempts - 1), 3600)
                            * INTERVAL '1 second'
                        )
                    END,
                    locked_until = NULL,
                    updated_at = NOW()
                WHERE message_id = %s
                """,
                (error[:2000], message_id),
            )

def get_retryable_messages(limit: int = 10) -> list[dict]:
    """Fetch messages ready for retry."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT message_id, wa_id, payload, attempts
                FROM public.whatsapp_message_inbox
                WHERE status = 'failed'
                  AND next_retry_at IS NOT NULL
                  AND next_retry_at <= NOW()
                  AND attempts < 5
                ORDER BY next_retry_at ASC
                LIMIT %s
                """,
                (limit,),
            )

            rows = cur.fetchall()

            return [
                {
                    "message_id": row[0],
                    "wa_id": row[1],
                    "payload": row[2],
                    "attempts": row[3],
                }
                for row in rows
            ]