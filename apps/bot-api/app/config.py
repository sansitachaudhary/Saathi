from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_env: str = "development"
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

    # Demo Mode (web chat). The endpoint is off while demo_api_key is empty.
    demo_api_key: str = ""
    demo_founder_phone: str = ""  # the founder whose ledger demo entries are saved in

    # Mentor dashboard. Mentor requests are saved, and mentors can log in, once both are set.
    supabase_url: str = ""
    supabase_anon_key: str = ""   # the public "anon"/publishable key, never the service key

    model_config = SettingsConfigDict(
    env_file=".env",
    extra="ignore"
)

settings = Settings()
