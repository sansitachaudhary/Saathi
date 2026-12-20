import json
from pathlib import Path
from app.whatsapp.parser import parse_webhook

FIX = Path(__file__).parent / "fixtures"

def load(name):
    return json.loads((FIX / name).read_text())

def test_parse_text():
    msgs = parse_webhook(load("text_message.json"))
    assert len(msgs) == 1
    assert msgs[0].type == "text"
    assert msgs[0].text == "aaj 40 packet bike"
    assert msgs[0].wa_id == "919999999999"

def test_parse_audio():
    msgs = parse_webhook(load("audio_message.json"))
    assert msgs[0].type == "audio"
    assert msgs[0].media_id == "media123"