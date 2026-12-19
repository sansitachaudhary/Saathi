from app.schemas.messages import IncomingMessage

def parse_webhook(payload: dict) -> list[IncomingMessage]:
    messages = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for m in value.get("messages", []):
                mtype = m.get("type")
                msg = IncomingMessage(
                    wa_id=m["from"],
                    message_id=m["id"],
                    type=mtype if mtype in ("text", "audio", "image") else "other",
                    timestamp=m.get("timestamp"),
                )
                if mtype == "text":
                    msg.text = m["text"]["body"]
                elif mtype in ("audio", "image"):
                    msg.media_id = m[mtype]["id"]
                    msg.mime_type = m[mtype].get("mime_type")
                messages.append(msg)
    return messages