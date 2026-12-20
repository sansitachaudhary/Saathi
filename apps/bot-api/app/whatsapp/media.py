import httpx
from app.config import settings
from app.whatsapp.client import BASE

async def download_media(media_id: str) -> tuple[bytes, str]:
    if settings.dry_run:
        return b"fake-audio-bytes", "audio/ogg"

    headers = {"Authorization": f"Bearer {settings.whatsapp_token}"}
    async with httpx.AsyncClient() as client:
        meta = (await client.get(f"{BASE}/{media_id}", headers=headers)).json()
        file = await client.get(meta["url"], headers=headers)
        return file.content, meta.get("mime_type", "")