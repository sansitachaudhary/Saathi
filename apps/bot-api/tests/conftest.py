import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings
from app.whatsapp import client as wa_client
from app.services import dedup

@pytest.fixture(autouse=True)
def dry_run_and_clean_state():
    settings.dry_run = True
    wa_client.OUTBOX.clear()
    dedup.reset()
    yield

@pytest.fixture
def client():
    return TestClient(app)