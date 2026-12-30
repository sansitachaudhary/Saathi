from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    dry_run: bool = True
    mentor_demo_mode: bool = False
    whatsapp_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_verify_token: str = "saathi-verify-123"
    whatsapp_app_secret: str = ""
    graph_api_version: str = "v21.0"

    # Role 2 (AI and voice). Off by default so tests and local runs need no keys.
    # On: install packages/ai and packages/speech, and set credentials
    # (GEMINI_API_KEY and SARVAM_API_KEY).
    use_real_ai: bool = False
    gemini_api_key: str = ""
    gemini_model: str = ""        # empty = the default in packages/ai
    sarvam_api_key: str = ""
    voice_replies: bool = False   # also send each reply as audio (TTS)

    model_config = SettingsConfigDict(
    env_file=".env",
    extra="ignore"
)

settings = Settings()
