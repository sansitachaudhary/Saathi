import hmac
import hashlib

from app.config import settings


def verify_signature(
    raw_body: bytes,
    signature_header: str | None,
) -> bool:
    app_secret = settings.whatsapp_app_secret

    if not app_secret:
        return settings.app_env.lower() != "production"

    if not signature_header:
        return False

    expected = "sha256=" + hmac.new(
        app_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(expected, signature_header)
