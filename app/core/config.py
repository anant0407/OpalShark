from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_default_model: str = "llama3"

    # Application
    app_env: str = "development"
    log_level: str = "INFO"
    output_dir: str = "./output"

    # Database
    database_url: str = "sqlite:///./adr_agent.db"


@lru_cache
def get_settings() -> Settings:
    return Settings()
