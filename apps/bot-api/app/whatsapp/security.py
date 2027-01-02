import hmac
import hashlib

from app.config import settings


def verify_signature(
    raw_body: bytes,
    signature_header: str | None,
) -> bool:

    if not settings.whatsapp_app_secret:
        return settings.dry_run

    if not signature_header:
        return False

    expected = "sha256=" + hmac.new(
        settings.whatsapp_app_secret.encode(),
        raw_body,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(
        expected,
        signature_header,
    )