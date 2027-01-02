
from app.schemas.messages import IncomingMessage


def parse_webhook(payload: dict) -> list[IncomingMessage]:
    messages = []

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            if change.get("field") != "messages":
                continue

            value = change.get("value", {})

            for m in value.get("messages", []):
                mtype = m.get("type")

                msg = IncomingMessage(
                    wa_id=m["from"],
                    message_id=m["id"],
                    type="other",
                    timestamp=m.get("timestamp"),
                )

                if mtype == "text":
                    msg.type = "text"
                    msg.text = m.get("text", {}).get("body", "")

                elif mtype in ("audio", "image"):
                    msg.type = mtype
                    media = m.get(mtype, {})
                    msg.media_id = media.get("id")
                    msg.mime_type = media.get("mime_type")

                elif mtype == "interactive":
                    interactive = m.get("interactive", {})

                    reply = (
                        interactive.get("button_reply")
                        or interactive.get("list_reply")
                    )

                    if reply:
                        msg.type = "text"
                        msg.text = reply.get("title", "")

                messages.append(msg)

    return messages
