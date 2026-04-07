from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CompanyListItem(BaseModel):
    id: int
    company_name: str
    industry: str
    business_model: str
    summary: str


class CompanyDetail(BaseModel):
    id: int
    company_name: str
    website: str | None
    description: str
    industry: str
    business_model: str
    summary: str
    use_case: str
    analysis_status: str

    source_name: str | None
    source_url: str | None
    analysis_error: str | None
    analyzed_at: datetime | None
    created_at: datetime
    updated_at: datetime
