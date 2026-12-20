import pytest
from app.whatsapp.client import send_audio, OUTBOX

@pytest.mark.asyncio
async def test_send_audio_dry_run():
    result = await send_audio("919999999999", b"fake-ogg")
    assert result == {"dry_run": True}
    assert OUTBOX[0]["type"] == "audio"
    assert OUTBOX[0]["size"] == 8