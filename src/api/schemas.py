from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ApiError(BaseModel):
    code: str
    detail: Any


class ErrorResponse(BaseModel):
    success: bool
    message: str
    error: ApiError


class HealthData(BaseModel):
    status: str


class HealthResponse(BaseModel):
    success: bool
    message: str
    data: HealthData


class CompanyListItem(BaseModel):
    id: int
    company_name: str
    industry: str
    business_model: str
    summary: str


class CompanyListMeta(BaseModel):
    total: int
    page: int
    limit: int
    has_next: bool


class CompanyListResponse(BaseModel):
    success: bool
    message: str
    data: list[CompanyListItem]
    meta: CompanyListMeta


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


class CompanyDetailResponse(BaseModel):
    success: bool
    message: str
    data: CompanyDetail


class CollectionOperationData(BaseModel):
    collected: int
    inserted: int
    skipped: int


class CollectionOperationRequest(BaseModel):
    limit: int | None = Field(default=None, ge=1, le=50)


class CollectionOperationResponse(BaseModel):
    success: bool
    message: str
    data: CollectionOperationData


class EnrichmentOperationData(BaseModel):
    processed: int
    completed: int
    failed: int


class EnrichmentOperationResponse(BaseModel):
    success: bool
    message: str
    data: EnrichmentOperationData


class OperationsStatusData(BaseModel):
    total_companies: int
    completed: int
    pending: int
    failed: int


class OperationsStatusResponse(BaseModel):
    success: bool
    message: str
    data: OperationsStatusData
