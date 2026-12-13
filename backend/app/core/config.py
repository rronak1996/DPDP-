"""Application configuration using Pydantic Settings."""
from typing import List, Union
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "DPDP Self-Check Backend"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Server Configuration
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    ALLOWED_ORIGINS: Union[List[str], str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ]

    # Security: Allow scanning localhost/private IPs (disabled by default, enabled for local development)
    ALLOW_LOCAL_URLS: bool = False

    # Database Configuration (PostgreSQL default, fallback SQLite for quick dev/tests)
    DATABASE_URL: str = "sqlite+aiosqlite:///./dpdp_self_check.db"

    # Scanner Settings
    PLAYWRIGHT_HEADLESS: bool = True
    SCAN_TIMEOUT_SECONDS: int = 30
    MAX_PAGE_SIZE_KB: int = 2048

    # LLM Settings (Optional / strictly for ambiguous interpretation)
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gemini-1.5-flash"

    # Rules Directory Path
    RULES_DIR: str = "../rules"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, list):
            return v
        return ["*"]


settings = Settings()
