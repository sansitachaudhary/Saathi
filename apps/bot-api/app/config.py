from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    dry_run: bool = True
    whatsapp_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_verify_token: str = "saathi-verify-123"
    whatsapp_app_secret: str = ""
    graph_api_version: str = "v21.0"

    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()