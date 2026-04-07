from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CompanyListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_name: str
    industry: str | None
    business_model: str | None
    summary: str | None


class CompanyDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_name: str
    website: str | None
    description: str
    industry: str | None
    business_model: str | None
    summary: str | None
    use_case: str | None
    analysis_status: str

    source_name: str | None
    source_url: str | None
    analysis_error: str | None
    analyzed_at: datetime | None
    created_at: datetime
    updated_at: datetime
