
from pathlib import Path

import pytest

from schemes_kb import get_scheme, search
from schemes_kb.loader import load_schemes


SCHEME_IDS = [
    "pmegp",
    "udyam",
    "mudra",
    "gst",
    "fssai",
]


# LOADER TESTS

def test_load_all_schemes():
    schemes = load_schemes(include_drafts=True)

    assert len(schemes) == 5


def test_unique_scheme_ids():
    schemes = load_schemes(include_drafts=True)

    ids = [scheme.id for scheme in schemes]

    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("scheme_id", SCHEME_IDS)
def test_get_scheme(scheme_id):
    scheme = get_scheme(
        scheme_id,
        include_drafts=True,
    )

    assert scheme.id == scheme_id
    assert scheme.name
    assert scheme.summary_simple
    assert scheme.eligibility
    assert scheme.benefits
    assert scheme.source.url

@pytest.mark.parametrize("scheme_id", SCHEME_IDS)
def test_source_file_exists(scheme_id):
    scheme = get_scheme(
        scheme_id,
        include_drafts=True,
    )

    assert scheme.source.proof_file

    package_root = Path(__file__).resolve().parents[1]

    source_path = (
        package_root / scheme.source.proof_file
    )

    assert source_path.is_file(), (
        f"Source file not found for {scheme_id}: {source_path}"
    )


def test_verified_only_by_default():
    schemes = load_schemes()

    assert all(
        scheme.status == "verified"
        for scheme in schemes
    )


# SEARCH TESTS

def test_search_registration():
    results = search(
        "registration",
        include_drafts=True,
    )

    ids = [scheme.id for scheme in results]

    assert "udyam" in ids
    assert "gst" in ids
    assert "fssai" in ids


def test_search_subsidy():
    results = search(
        "subsidy",
        include_drafts=True,
    )

    assert "pmegp" in [
        scheme.id for scheme in results
    ]


def test_search_mudra():
    results = search(
        "mudra",
        include_drafts=True,
    )

    assert "mudra" in [
        scheme.id for scheme in results
    ]


def test_search_no_match():
    results = search(
        "xyznonexistentscheme123",
        include_drafts=True,
    )

    assert len(results) == 0


def test_search_excludes_drafts():
    results = search("registration")

    assert all(
        scheme.status == "verified"
        for scheme in results
    )
