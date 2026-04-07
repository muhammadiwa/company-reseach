from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    database_url: str = "sqlite:///./company_research.db"
    company_source_url: str = "https://yc-oss.github.io/api/companies/top.json"
    collection_limit: int = 10
    log_level: str = "INFO"
    openai_api_key: str | None = None
    openai_model: str = "gpt-5-mini"


def get_settings() -> Settings:
    return Settings(
        database_url=os.getenv("DATABASE_URL", "sqlite:///./company_research.db"),
        company_source_url=os.getenv(
            "COMPANY_SOURCE_URL", "https://yc-oss.github.io/api/companies/top.json"
        ),
        collection_limit=int(os.getenv("COLLECTION_LIMIT", "10")),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-5-mini"),
    )
