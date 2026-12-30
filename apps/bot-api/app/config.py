
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    dry_run: bool = True
    mentor_demo_mode: bool = False

    whatsapp_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_verify_token: str = "saathi-verify-123"
    whatsapp_app_secret: str = ""

    # Telegram integration
    telegram_bot_token: str = ""
    telegram_webhook_secret: str = ""
    telegram_enabled: bool = False

    graph_api_version: str = "v21.0"

    # Role 2 (AI and voice)
    use_real_ai: bool = False
    gemini_api_key: str = ""
    sarvam_api_key: str = ""
    voice_replies: bool = False

    model_config = SettingsConfigDict(env_file=".env")
