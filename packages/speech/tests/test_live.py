"""Round trip against the real Sarvam API: speak a sentence, then transcribe it back.

    $env:SARVAM_API_KEY = "..."      # from dashboard.sarvam.ai
    python -m pytest -m live -v
"""
import os

import pytest

from saathi_speech import synthesize, transcribe

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(not os.environ.get("SARVAM_API_KEY"), reason="SARVAM_API_KEY not set"),
]


async def test_round_trip_hindi():
    audio, mime = await synthesize("आज चालीस पैकेट बिके।")
    assert len(audio) > 1000
    t = await transcribe(audio, mime, language_code="hi-IN")
    assert "पैकेट" in t.text or "packet" in t.text.lower()
