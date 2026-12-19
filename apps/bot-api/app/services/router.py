from app.schemas.messages import IncomingMessage
from app.whatsapp.client import send_text
from app.whatsapp.media import download_media

async def handle_message(msg: IncomingMessage):
    if msg.type == "text":
        await send_text(msg.wa_id, f"Echo: {msg.text}")

    elif msg.type == "audio":
        audio_bytes, mime = await download_media(msg.media_id)
        # TODO (role 2): text = await transcribe(audio_bytes)
        await send_text(msg.wa_id, f"Voice note received ({len(audio_bytes)} bytes)")

    elif msg.type == "image":
        await send_text(msg.wa_id, "Image received")

    else:
        await send_text(msg.wa_id, "Sorry, I can't read that yet.")