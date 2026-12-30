
"""Tests for the local mentor demo API."""

from uuid import uuid4

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import settings
from app.api.mentor import router

from app.services.mentor_handoff import HandoffRequest

from app.services.mentor_demo import (
    create_demo_handoff,
    clear_demo_handoffs,
    get_demo_founder,
    get_demo_handoff_count,
)


BASE_URL = "/demo/mentor/handoffs"


@pytest.fixture(autouse=True)
def isolated_demo_store(monkeypatch):
    monkeypatch.setattr(settings, "dry_run", True)
    monkeypatch.setattr(settings, "mentor_demo_mode", True)

    clear_demo_handoffs()

    yield

    clear_demo_handoffs()


@pytest.fixture
def mentor_app():
    app = FastAPI()
    app.include_router(router)
    return app


@pytest.fixture
def mentor_client(mentor_app):
    with TestClient(
        mentor_app,
        client=("127.0.0.1", 50000),
    ) as client:
        yield client


def make_request(**overrides):
    founder = get_demo_founder("test-founder")

    data = {
        "founder_id": founder.founder_id,
        "founder_first_name": founder.first_name,
        "business": founder.business_name,
        "location": founder.location,
        "need": "Help understanding business funding options",
        "consent_given": True,
        "ledger_consent": False,
        "ledger_highlights": [],
    }

    data.update(overrides)

    return HandoffRequest(**data)


@pytest.fixture
def handoff_id():
    return create_demo_handoff(make_request())


def test_empty_handoff_list(mentor_client):
    response = mentor_client.get(BASE_URL)

    assert response.status_code == 200
    assert response.json() == {
        "demo": True,
        "handoffs": [],
    }


def test_list_handoffs(mentor_client, handoff_id):
    response = mentor_client.get(BASE_URL)

    assert response.status_code == 200

    data = response.json()

    assert data["demo"] is True
    assert len(data["handoffs"]) == 1
    assert data["handoffs"][0]["id"] == handoff_id


def test_get_handoff_details(mentor_client, handoff_id):
    response = mentor_client.get(
        f"{BASE_URL}/{handoff_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == handoff_id
    assert data["founderFirstName"] == "Demo Founder"
    assert data["business"] == "Demo Papad Business"
    assert data["location"] == "Demo Town"
    assert data["status"] == "pending"
    assert data["consentGiven"] is True
    assert data["createdAt"]


def test_accept_pending_request(mentor_client, handoff_id):
    response = mentor_client.patch(
        f"{BASE_URL}/{handoff_id}",
        json={"status": "accepted"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "accepted"


def test_complete_request_lifecycle(
    mentor_client,
    handoff_id,
):
    url = f"{BASE_URL}/{handoff_id}"

    accepted = mentor_client.patch(
        url,
        json={"status": "accepted"},
    )

    assert accepted.status_code == 200

    resolved = mentor_client.patch(
        url,
        json={"status": "done"},
    )

    assert resolved.status_code == 200
    assert resolved.json()["status"] == "done"

    saved = mentor_client.get(url)

    assert saved.status_code == 200
    assert saved.json()["status"] == "done"


def test_decline_pending_request(
    mentor_client,
    handoff_id,
):
    response = mentor_client.patch(
        f"{BASE_URL}/{handoff_id}",
        json={"status": "declined"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "declined"


def test_cannot_resolve_pending_request(
    mentor_client,
    handoff_id,
):
    url = f"{BASE_URL}/{handoff_id}"

    response = mentor_client.patch(
        url,
        json={"status": "done"},
    )

    assert response.status_code == 409
    assert mentor_client.get(url).json()["status"] == "pending"


@pytest.mark.parametrize(
    "new_status",
    ["accepted", "declined", "done"],
)
def test_declined_request_is_terminal(
    mentor_client,
    handoff_id,
    new_status,
):
    url = f"{BASE_URL}/{handoff_id}"

    response = mentor_client.patch(
        url,
        json={"status": "declined"},
    )

    assert response.status_code == 200

    response = mentor_client.patch(
        url,
        json={"status": new_status},
    )

    assert response.status_code == 409
    assert mentor_client.get(url).json()["status"] == "declined"


@pytest.mark.parametrize(
    "new_status",
    ["accepted", "declined", "done"],
)
def test_resolved_request_is_terminal(
    mentor_client,
    handoff_id,
    new_status,
):
    url = f"{BASE_URL}/{handoff_id}"

    assert mentor_client.patch(
        url,
        json={"status": "accepted"},
    ).status_code == 200

    assert mentor_client.patch(
        url,
        json={"status": "done"},
    ).status_code == 200

    response = mentor_client.patch(
        url,
        json={"status": new_status},
    )

    assert response.status_code == 409
    assert mentor_client.get(url).json()["status"] == "done"


def test_missing_handoff_returns_404(mentor_client):
    response = mentor_client.get(
        f"{BASE_URL}/{uuid4()}"
    )

    assert response.status_code == 404


def test_update_missing_handoff_returns_404(
    mentor_client,
):
    response = mentor_client.patch(
        f"{BASE_URL}/{uuid4()}",
        json={"status": "accepted"},
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {"status": "invalid"},
        {"status": "pending"},
        {"status": "withdrawn"},
        {"status": None},
        {},
    ],
)
def test_invalid_status_payload(
    mentor_client,
    handoff_id,
    payload,
):
    response = mentor_client.patch(
        f"{BASE_URL}/{handoff_id}",
        json=payload,
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "dry_run,demo_mode",
    [
        (False, False),
        (False, True),
        (True, False),
    ],
)
def test_demo_mode_must_be_enabled(
    mentor_client,
    handoff_id,
    monkeypatch,
    dry_run,
    demo_mode,
):
    monkeypatch.setattr(settings, "dry_run", dry_run)
    monkeypatch.setattr(
        settings,
        "mentor_demo_mode",
        demo_mode,
    )

    assert mentor_client.get(BASE_URL).status_code == 404

    url = f"{BASE_URL}/{handoff_id}"

    assert mentor_client.get(url).status_code == 404

    assert mentor_client.patch(
        url,
        json={"status": "accepted"},
    ).status_code == 404


def test_remote_client_is_blocked(
    mentor_app,
    handoff_id,
):
    with TestClient(
        mentor_app,
        client=("192.0.2.10", 50000),
    ) as client:

        assert client.get(BASE_URL).status_code == 403

        url = f"{BASE_URL}/{handoff_id}"

        assert client.get(url).status_code == 403

        assert client.patch(
            url,
            json={"status": "accepted"},
        ).status_code == 403


def test_ipv6_local_client_is_allowed(mentor_app):
    with TestClient(
        mentor_app,
        client=("::1", 50000),
    ) as client:

        assert client.get(BASE_URL).status_code == 200


def test_ledger_not_exposed_without_consent(
    mentor_client,
    handoff_id,
):
    response = mentor_client.get(
        f"{BASE_URL}/{handoff_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["ledgerConsent"] is False
    assert data["ledgerHighlights"] == []


def test_handoff_requires_founder_consent():
    with pytest.raises(ValidationError):
        create_demo_handoff(
            make_request(consent_given=False)
        )

    assert get_demo_handoff_count() == 0


def test_ledger_requires_separate_consent():
    with pytest.raises(ValidationError):
        create_demo_handoff(
            make_request(
                ledger_consent=False,
                ledger_highlights=[
                    "Synthetic ledger summary"
                ],
            )
        )

    assert get_demo_handoff_count() == 0


def test_demo_does_not_expose_ledger_even_with_consent(
    mentor_client,
):
    record_id = create_demo_handoff(
        make_request(
            ledger_consent=True,
            ledger_highlights=[
                "Synthetic ledger summary"
            ],
        )
    )

    response = mentor_client.get(
        f"{BASE_URL}/{record_id}"
    )

    assert response.status_code == 200
    assert response.json()["ledgerHighlights"] == []
    assert response.json()["ledgerConsent"] is False


def test_sensitive_identifiers_are_not_exposed(
    mentor_client,
    handoff_id,
):
    response = mentor_client.get(
        f"{BASE_URL}/{handoff_id}"
    )

    data = response.json()

    forbidden_fields = {
        "founder_id",
        "founderId",
        "business_id",
        "businessId",
        "phone",
        "phone_number",
        "phoneNumber",
        "aadhaar",
        "pan",
        "bankAccount",
    }

    assert forbidden_fields.isdisjoint(data.keys())


def test_multiple_requests_are_independent(
    mentor_client,
):
    first_id = create_demo_handoff(make_request())
    second_id = create_demo_handoff(make_request())

    assert first_id != second_id

    response = mentor_client.patch(
        f"{BASE_URL}/{first_id}",
        json={"status": "accepted"},
    )

    assert response.status_code == 200

    first = mentor_client.get(
        f"{BASE_URL}/{first_id}"
    ).json()

    second = mentor_client.get(
        f"{BASE_URL}/{second_id}"
    ).json()

    assert first["status"] == "accepted"
    assert second["status"] == "pending"


def test_latest_request_appears_first(mentor_client):
    first_id = create_demo_handoff(make_request())
    second_id = create_demo_handoff(make_request())

    response = mentor_client.get(BASE_URL)

    records = response.json()["handoffs"]

    assert records[0]["id"] == second_id
    assert records[1]["id"] == first_id
