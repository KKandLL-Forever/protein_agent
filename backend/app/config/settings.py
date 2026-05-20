from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    llm_provider: Literal["deepseek", "openai", "anthropic", "fake"] = "deepseek"
    llm_model: str = "deepseek-chat"
    llm_api_key: str
    llm_base_url: str | None = None

    protein_backend: Literal["mock", "hf", "local"] = "mock"
    hf_api_token: str | None = None

    sqlite_path: str = "./data/agent.db"
    checkpoint_path: str = "./data/checkpoints.db"
    log_level: str = "INFO"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])


def get_settings() -> Settings:
    return Settings()
