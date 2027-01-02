import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings
from app.whatsapp import client as wa_client
from app.services import dedup
from packages.db.config import settings as db_settings

@pytest.fixture(autouse=True)
def dry_run_and_clean_state(monkeypatch):
    # A developer's .env may turn on real AI, voice and the database. Tests must
    # never use them; a test that needs one of these switches sets it itself.
    monkeypatch.setattr(settings, "dry_run", True)
    monkeypatch.setattr(settings, "use_real_ai", False)
    monkeypatch.setattr(settings, "voice_replies", False)
    monkeypatch.setattr(settings, "mentor_demo_mode", False)
    monkeypatch.setattr(settings, "gemini_api_key", "")
    monkeypatch.setattr(settings, "sarvam_api_key", "")
    monkeypatch.setattr(settings, "demo_api_key", "")
    monkeypatch.setattr(settings, "demo_founder_phone", "")
    monkeypatch.setattr(settings, "supabase_url", "")
    monkeypatch.setattr(settings, "supabase_anon_key", "")
    monkeypatch.setattr(db_settings, "DATABASE_URL", "")
    wa_client.OUTBOX.clear()
    dedup.reset()
    yield

@pytest.fixture
def client():
    return TestClient(app)