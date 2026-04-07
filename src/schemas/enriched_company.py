from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict, field_validator

ALLOWED_BUSINESS_MODELS = {
    "B2B",
    "B2C",
    "SaaS",
    "Marketplace",
    "API",
    "Enterprise Software",
    "B2B SaaS",
    "B2C SaaS",
    "B2B Marketplace",
    "B2C Marketplace",
}


class EnrichedCompany(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    industry: str
    business_model: str
    summary: str
    use_case: str

    @field_validator("industry", "business_model", "summary", "use_case")
    @classmethod
    def validate_non_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("value must not be empty")
        return value.strip()

    @field_validator("industry", "business_model")
    @classmethod
    def validate_short_labels(cls, value: str) -> str:
        if len(value) > 80:
            raise ValueError("label is too long")
        return value

    @field_validator("summary")
    @classmethod
    def validate_summary_length(cls, value: str) -> str:
        if len(value) > 240:
            raise ValueError("summary is too long")
        sentence_count = len(re.findall(r"[.!?](?:\s|$)", value))
        if sentence_count != 1:
            raise ValueError("summary must be exactly one sentence")
        return value

    @field_validator("use_case")
    @classmethod
    def validate_use_case_length(cls, value: str) -> str:
        if len(value) > 240:
            raise ValueError("use_case is too long")
        return value

    @field_validator("business_model")
    @classmethod
    def validate_business_model_category(cls, value: str) -> str:
        if value not in ALLOWED_BUSINESS_MODELS:
            allowed_values = ", ".join(sorted(ALLOWED_BUSINESS_MODELS))
            raise ValueError(f"business_model must be one of: {allowed_values}")
        return value
