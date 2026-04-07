from __future__ import annotations

from pydantic import BaseModel, ConfigDict, HttpUrl, field_validator


class CollectedCompany(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    company_name: str
    description: str
    website: HttpUrl | None = None
    source_name: str
    source_url: str

    @field_validator("company_name", "description", "source_name", "source_url")
    @classmethod
    def validate_non_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("value must not be empty")
        return value.strip()
