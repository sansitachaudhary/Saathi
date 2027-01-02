import hashlib
import hmac

from app.whatsapp.security import verify_signature
from app.config import settings


def test_valid_signature(monkeypatch):
    secret = "test-app-secret"
    body = b'{"object":"whatsapp_business_account"}'

    monkeypatch.setattr(settings, "whatsapp_app_secret", secret)

    signature = "sha256=" + hmac.new(
        secret.encode(),
        body,
        hashlib.sha256,
    ).hexdigest()

    assert verify_signature(body, signature) is True


def test_invalid_signature(monkeypatch):
    monkeypatch.setattr(settings, "whatsapp_app_secret", "test-app-secret")

    assert verify_signature(b'{"test":true}', "sha256=invalid") is False


def test_missing_signature(monkeypatch):
    monkeypatch.setattr(settings, "whatsapp_app_secret", "test-app-secret")

    assert verify_signature(b'{"test":true}', None) is False


def test_missing_secret_in_production(monkeypatch):
    monkeypatch.setattr(settings, "whatsapp_app_secret", "")
    monkeypatch.setattr(settings, "app_env", "production")

    assert verify_signature(b'{"test":true}', None) is False


def test_missing_secret_in_development(monkeypatch):
    monkeypatch.setattr(settings, "whatsapp_app_secret", "")
    monkeypatch.setattr(settings, "app_env", "development")

    assert verify_signature(b'{"test":true}', None) is True