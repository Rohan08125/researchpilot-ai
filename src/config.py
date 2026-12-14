from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    research_mode: Literal["offline", "live"] = "offline"
    research_db: str = "data/research.sqlite3"
    groq_model: str = "openai/gpt-oss-20b"
    groq_api_key: SecretStr | None = None
    tavily_api_key: SecretStr | None = None
