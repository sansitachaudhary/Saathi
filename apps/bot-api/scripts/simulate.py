"""Usage:
    python scripts/simulate.py text "aaj 40 packet bike"
    python scripts/simulate.py audio
"""
import sys
import uuid
import httpx

URL = "http://localhost:8000/webhook"

def payload(msg: dict) -> dict:
    return {
        "object": "whatsapp_business_account",
        "entry": [{
            "id": "123",
            "changes": [{
                "field": "messages",
                "value": {
                    "messaging_product": "whatsapp",
                    "metadata": {"phone_number_id": "123456"},
                    "contacts": [{"profile": {"name": "Sunita"}, "wa_id": "919999999999"}],
                    "messages": [msg],
                },
            }],
        }],
    }

def main():
    kind = sys.argv[1] if len(sys.argv) > 1 else "text"
    base = {"from": "919999999999", "id": f"wamid.{uuid.uuid4().hex}", "timestamp": "1700000000"}
    if kind == "text":
        msg = {**base, "type": "text", "text": {"body": " ".join(sys.argv[2:]) or "hello"}}
    elif kind == "audio":
        msg = {**base, "type": "audio", "audio": {"id": "media123", "mime_type": "audio/ogg"}}
    else:
        msg = {**base, "type": "image", "image": {"id": "media456", "mime_type": "image/jpeg"}}
    r = httpx.post(URL, json=payload(msg))
    print(r.status_code, r.json())

if __name__ == "__main__":
    main()