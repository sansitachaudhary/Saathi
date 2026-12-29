
"""Tests for Saathi's scheme guidance service."""

from datetime import date

import pytest

from schemes_kb import Scheme, SchemeSource

from app.services import scheme_guidance as guidance


def mock_scheme(
    status="verified",
    documents=None,
    steps=None,
):
    return Scheme(
        id="udyam",
        name="Test Udyam",
        category="registration",
        summary_simple="Synthetic test data.",
        documents_required=(
            documents if documents is not None
            else ["Identity information", "PAN information"]
        ),
        steps=(
            steps if steps is not None
            else ["Open official portal", "Submit declaration"]
        ),
        source=SchemeSource(
            url="https://example.invalid",
            accessed_on=date.today(),
            verified_by="Test fixture",
            proof_file="synthetic-test.pdf",
        ),
        status=status,
        last_reviewed=date.today(),
    )


@pytest.fixture
def verified_scheme(monkeypatch):
    scheme = mock_scheme()

    monkeypatch.setattr(
        guidance,
        "get_verified_scheme",
        lambda scheme_id: scheme,
    )

    return scheme


def test_documents(verified_scheme):
    result = guidance.get_scheme_guidance(
        "udyam", mode="documents"
    )

    assert result.status == "available"
    assert "Document checklist:" in result.reply
    assert "Identity information" in result.reply
    assert "PAN information" in result.reply


def test_application_steps(verified_scheme):
    result = guidance.get_scheme_guidance(
        "udyam", mode="application"
    )

    assert result.status == "available"
    assert "Application steps:" in result.reply
    assert "Open official portal" in result.reply
    assert "Submit declaration" in result.reply


def test_complete_guidance(verified_scheme):
    result = guidance.get_scheme_guidance(
        "udyam"
    )

    assert "Document checklist:" in result.reply
    assert "Application steps:" in result.reply


def test_official_source(verified_scheme):
    result = guidance.get_scheme_guidance(
        "udyam"
    )

    assert "https://example.invalid" in result.reply


def test_privacy_notice(verified_scheme):
    result = guidance.get_scheme_guidance(
        "udyam"
    )

    assert "OTP" in result.reply
    assert "share na karein" in result.reply


def test_no_approval_guarantee(verified_scheme):
    result = guidance.get_scheme_guidance(
        "udyam"
    )

    assert "guarantee nahi hai" in result.reply


def test_missing_documents(monkeypatch):
    scheme = mock_scheme(documents=[])

    monkeypatch.setattr(
        guidance,
        "get_verified_scheme",
        lambda scheme_id: scheme,
    )

    result = guidance.get_scheme_guidance(
        "udyam", mode="documents"
    )

    assert "abhi available nahi" in result.reply


def test_missing_application_steps(monkeypatch):
    scheme = mock_scheme(steps=[])

    monkeypatch.setattr(
        guidance,
        "get_verified_scheme",
        lambda scheme_id: scheme,
    )

    result = guidance.get_scheme_guidance(
        "udyam", mode="application"
    )

    assert "abhi available nahi" in result.reply


def test_unavailable_scheme(monkeypatch):
    monkeypatch.setattr(
        guidance,
        "get_verified_scheme",
        lambda scheme_id: None,
    )

    result = guidance.get_scheme_guidance(
        "udyam"
    )

    assert result.status == "unavailable"


def test_draft_scheme_blocked(monkeypatch):
    scheme = mock_scheme(status="draft")

    monkeypatch.setattr(
        guidance,
        "get_verified_scheme",
        lambda scheme_id: scheme,
    )

    result = guidance.get_scheme_guidance(
        "udyam"
    )

    assert result.status == "unavailable"
    assert "Identity information" not in result.reply


def test_invalid_mode(verified_scheme):
    result = guidance.get_scheme_guidance(
        "udyam", mode="unknown"
    )

    assert result.status == "invalid_mode"


def test_documents_only(verified_scheme):
    result = guidance.get_scheme_guidance(
        "udyam", mode="documents"
    )

    assert "Application steps:" not in result.reply


def test_application_only(verified_scheme):
    result = guidance.get_scheme_guidance(
        "udyam", mode="application"
    )

    assert "Document checklist:" not in result.reply
