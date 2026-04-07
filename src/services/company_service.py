from __future__ import annotations

from collections.abc import Sequence

from src.api.schemas import CompanyDetail, CompanyDetailResponse, CompanyListItem, CompanyListMeta, CompanyListResponse
from src.db.repository import CompanyRepository

UNKNOWN_VALUE = "Unknown"
SUMMARY_FALLBACK = "Analysis unavailable."
USE_CASE_FALLBACK = "Use case unavailable."


class CompanyService:
    def __init__(self, repository: CompanyRepository) -> None:
        self.repository = repository

    def list_companies(
        self,
        *,
        industry: str | None = None,
        search: str | None = None,
        page: int = 1,
        limit: int = 10,
    ) -> CompanyListResponse:
        offset = (page - 1) * limit
        companies, total = self.repository.list_filtered_paginated(
            industry=industry,
            search=search,
            offset=offset,
            limit=limit,
        )
        items = [self._to_list_item(company) for company in companies]
        return CompanyListResponse(
            success=True,
            message="Companies retrieved successfully.",
            data=items,
            meta=CompanyListMeta(
                total=total,
                page=page,
                limit=limit,
                has_next=(page * limit) < total,
            ),
        )

    def get_company(self, company_id: int) -> CompanyDetailResponse | None:
        company = self.repository.get_by_id(company_id)
        if company is None:
            return None
        return CompanyDetailResponse(
            success=True,
            message="Company retrieved successfully.",
            data=self._to_detail(company),
        )

    def _to_list_item(self, company: object) -> CompanyListItem:
        return CompanyListItem(
            id=company.id,
            company_name=company.company_name,
            industry=company.industry or UNKNOWN_VALUE,
            business_model=company.business_model or UNKNOWN_VALUE,
            summary=company.summary or SUMMARY_FALLBACK,
        )

    def _to_detail(self, company: object) -> CompanyDetail:
        return CompanyDetail(
            id=company.id,
            company_name=company.company_name,
            website=company.website,
            description=company.description,
            industry=company.industry or UNKNOWN_VALUE,
            business_model=company.business_model or UNKNOWN_VALUE,
            summary=company.summary or SUMMARY_FALLBACK,
            use_case=company.use_case or USE_CASE_FALLBACK,
            analysis_status=company.analysis_status,
            source_name=company.source_name,
            source_url=company.source_url,
            analysis_error=company.analysis_error,
            analyzed_at=company.analyzed_at,
            created_at=company.created_at,
            updated_at=company.updated_at,
        )
