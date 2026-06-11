from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    prospeo_api_key: str
    brevo_api_key: str

    sender_email: str
    sender_name: str

    max_lookalikes: int = 10
    dry_run: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

def get_settings() -> Settings:
    return Settings()