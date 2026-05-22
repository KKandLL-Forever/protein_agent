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

    structure_backend: Literal["mock", "esmatlas", "replicate", "local"] = "mock"
    replicate_api_token: str | None = None
    replicate_esmfold_version: str = "f1a3a76a39b0d24ed95b85d2c89aac4f70c3d22ed7e9b9e7e0fa01ff8d2c1a0c"

    sqlite_path: str = "./data/agent.db"
    checkpoint_path: str = "./data/checkpoints.db"
    log_level: str = "INFO"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])


def get_settings() -> Settings:
    return Settings()
