from __future__ import annotations

from pydantic import BaseModel, ConfigDict, field_validator

from src.schemas.enriched_company import ALLOWED_BUSINESS_MODELS


class ResearchAnalysis(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    industry: str
    business_model: str

    @field_validator("industry", "business_model")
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

    @field_validator("business_model")
    @classmethod
    def validate_business_model_category(cls, value: str) -> str:
        if value not in ALLOWED_BUSINESS_MODELS:
            allowed_values = ", ".join(sorted(ALLOWED_BUSINESS_MODELS))
            raise ValueError(f"business_model must be one of: {allowed_values}")
        return value


class SummaryAnalysis(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    summary: str
    use_case: str

    @field_validator("summary", "use_case")
    @classmethod
    def validate_non_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("value must not be empty")
        return value.strip()

    @field_validator("summary")
    @classmethod
    def validate_summary_length(cls, value: str) -> str:
        if len(value) > 240:
            raise ValueError("summary is too long")
        sentence_count = sum(1 for char in value if char in ".!?")
        if sentence_count != 1:
            raise ValueError("summary must be exactly one sentence")
        return value

    @field_validator("use_case")
    @classmethod
    def validate_use_case_length(cls, value: str) -> str:
        if len(value) > 240:
            raise ValueError("use_case is too long")
        return value
