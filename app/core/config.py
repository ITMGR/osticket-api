"""
Application settings loaded from environment variables.
"""

import os
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # Database
    db_host: str = "osticket-mysql"
    db_port: int = 3306
    db_user: str = "osticket"
    db_password: str = "osticket"
    db_name: str = "osticket"

    # API auth
    api_keys: str = ""  # comma-separated list of valid API keys
    api_key_header: str = "X-API-Key"

    # CORS
    cors_origins: List[str] = ["*"]

    # osTicket native API (for ticket creation that triggers hooks)
    osticket_url: str = "http://osticket"
    osticket_api_key: str = ""

    # OpenAI agent integration
    openai_api_key: str = ""
    openai_model: str = "gpt-5.5"
    openai_base_url: str = "https://api.openai.com/v1"

    # Pagination
    default_page_size: int = 25
    max_page_size: int = 100

    @property
    def database_url(self) -> str:
        return (
            f"mysql+aiomysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @property
    def valid_api_keys(self) -> set:
        if not self.api_keys:
            return set()
        return {k.strip() for k in self.api_keys.split(",") if k.strip()}

    @property
    def effective_openai_api_key(self) -> str:
        return self.openai_api_key or os.getenv("OPENAI_API_KEY", "")

    class Config:
        env_prefix = "OSTICKET_API_"
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
