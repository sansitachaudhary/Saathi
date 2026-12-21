# saathi-speech

Role 2. Sarvam AI speech for Saathi: WhatsApp voice note to text (`saaras:v4`) and
reply text to voice (`bulbul:v3`).

## Install and test (Windows PowerShell)
```
cd packages\speech
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
python -m pytest -v                       # offline
$env:SARVAM_API_KEY = "<key from dashboard.sarvam.ai>"
python -m pytest -m live -v               # real round trip
```

## Use
```python
from saathi_speech import transcribe, synthesize, EmptyTranscript

t = await transcribe(ogg_bytes, "audio/ogg")      # t.text, t.language_code
audio, mime = await synthesize("लिख लिया।")        # mp3 bytes, "audio/mpeg"
```

- `EmptyTranscript`: no speech heard. Reply "आवाज़ साफ़ नहीं आई। एक बार फिर बोलिए?"
- `SpeechError`: any other failure (key, quota, network).
- STT language is auto-detected by default. Pass `language_code="hi-IN"` to force Hindi.
- Replies are mp3. WhatsApp plays them as an audio file, not as a voice-note bubble.
  Switching to `codec="opus"` might give a voice-note bubble, but it's untested.
  Check it on a real phone first.
