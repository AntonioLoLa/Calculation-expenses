"""Runtime settings loaded from environment variables or ``.env``."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings; every field can be overridden by an env var."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    max_upload_mb: int = 5
    ai_enabled: bool = False
    #: Ollama generate endpoint; the default reaches the host from inside Docker.
    ollama_url: str = "http://host.docker.internal:11434/api/generate"
    ollama_model: str = "llama3.1:8b"


settings = Settings()
