"""Runs examples.yaml against the real Gemini API. Skipped by default (uses free-tier quota).

    python -m pytest -m live -v
"""
import asyncio
import os
from datetime import date
from pathlib import Path

import pytest
import yaml

from saathi_ai import extract

CASES = yaml.safe_load((Path(__file__).parent / "examples.yaml").read_text(encoding="utf-8"))
TODAY = date(2026, 12, 21)


def _close(a, b):
    return a is None and b is None or (a is not None and b is not None and abs(a - b) < 0.01)


@pytest.mark.live
@pytest.mark.skipif(not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")),
                    reason="GEMINI_API_KEY not set")
@pytest.mark.parametrize("case", CASES, ids=[c["text"] for c in CASES])
async def test_example(case):
    await asyncio.sleep(4)  # stay under free-tier requests-per-minute limits
    out = await extract(case["text"], today=TODAY, last_readback=case.get("last_readback"))
    assert out.intent == case["intent"]
    if "needs_clarification" in case:
        assert out.needs_clarification == case["needs_clarification"]
    expected = case["transactions"]
    assert len(out.transactions) == len(expected), out.transactions
    for got, want in zip(out.transactions, expected):
        for field, value in want.items():
            g = getattr(got, field)
            if isinstance(value, (int, float)) or value is None and field in ("amount", "quantity", "unit_price"):
                assert _close(g, value), f"{field}: got {g}, want {value}"
            else:
                assert g == value, f"{field}: got {g!r}, want {value!r}"
