"""Offline tests: httpx.MockTransport plays Sarvam, so no key or network needed."""
import base64
import json

import httpx
import pytest

from saathi_speech import EmptyTranscript, SpeechError, synthesize, transcribe


def mock_client(handler):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_transcribe_sends_multipart_and_reads_transcript():
    seen = {}

    def handler(request: httpx.Request):
        seen["url"] = str(request.url)
        seen["key"] = request.headers["api-subscription-key"]
        seen["body"] = request.content
        return httpx.Response(200, json={"request_id": "r1", "transcript": " आज 40 पैकेट बिके ",
                                         "language_code": "hi-IN"})

    async with mock_client(handler) as c:
        t = await transcribe(b"OGGDATA", "audio/ogg; codecs=opus", api_key="k", client=c)

    assert t.text == "आज 40 पैकेट बिके"
    assert t.language_code == "hi-IN"
    assert seen["url"] == "https://api.sarvam.ai/speech-to-text"
    assert seen["key"] == "k"
    assert b'filename="voice.ogg"' in seen["body"]
    assert b"saaras:v4" in seen["body"]
    assert b"OGGDATA" in seen["body"]


async def test_empty_transcript_raises_specific_error():
    async with mock_client(lambda r: httpx.Response(200, json={"transcript": "  "})) as c:
        with pytest.raises(EmptyTranscript):
            await transcribe(b"x", api_key="k", client=c)


async def test_api_error_message_is_surfaced():
    body = {"error": {"message": "Invalid API key", "code": "invalid_api_key_error"}}
    async with mock_client(lambda r: httpx.Response(403, json=body)) as c:
        with pytest.raises(SpeechError, match="403.*Invalid API key"):
            await transcribe(b"x", api_key="bad", client=c)


async def test_missing_key_raises(monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    with pytest.raises(SpeechError, match="SARVAM_API_KEY"):
        await transcribe(b"x")


async def test_synthesize_decodes_audio_and_returns_mime():
    seen = {}

    def handler(request: httpx.Request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"audios": [base64.b64encode(b"MP3BYTES").decode()]})

    async with mock_client(handler) as c:
        audio, mime = await synthesize("लिख लिया।", api_key="k", client=c)

    assert audio == b"MP3BYTES"
    assert mime == "audio/mpeg"
    assert seen["language_code"] == "hi-IN"
    assert seen["model"] == "bulbul:v3"
    assert seen["output_audio_codec"] == "mp3"


async def test_synthesize_rejects_empty_and_too_long_text():
    with pytest.raises(SpeechError):
        await synthesize("   ", api_key="k")
    with pytest.raises(SpeechError, match="too long"):
        await synthesize("क" * 2501, api_key="k")
