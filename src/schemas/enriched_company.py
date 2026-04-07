from __future__ import annotations

from pydantic import BaseModel, ConfigDict, field_validator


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
        return value

    @field_validator("use_case")
    @classmethod
    def validate_use_case_length(cls, value: str) -> str:
        if len(value) > 240:
            raise ValueError("use_case is too long")
        return value
