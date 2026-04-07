from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from src.db.models import AnalysisCache, Company
from src.schemas.enriched_company import EnrichedCompany


@dataclass
class CompanyCreate:
    company_name: str
    description: str
    website: str | None = None
    source_name: str | None = None
    source_url: str | None = None
    industry: str | None = None
    business_model: str | None = None
    summary: str | None = None
    use_case: str | None = None
    analysis_status: str = "pending"
    analysis_error: str | None = None
    analyzed_at: datetime | None = None


class CompanyRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, data: CompanyCreate) -> Company:
        company = Company(
            company_name=data.company_name,
            website=data.website,
            description=data.description,
            source_name=data.source_name,
            source_url=data.source_url,
            industry=data.industry,
            business_model=data.business_model,
            summary=data.summary,
            use_case=data.use_case,
            analysis_status=data.analysis_status,
            analysis_error=data.analysis_error,
            analyzed_at=data.analyzed_at,
        )
        self.session.add(company)
        self.session.commit()
        self.session.refresh(company)
        return company

    def get_by_name(self, company_name: str) -> Company | None:
        statement = select(Company).where(Company.company_name == company_name)
        return self.session.scalars(statement).first()

    def get_by_id(self, company_id: int) -> Company | None:
        return self.session.get(Company, company_id)

    def list_pending_analysis(self, limit: int | None = None) -> Sequence[Company]:
        statement = select(Company).where(Company.analysis_status != "completed").order_by(Company.id)
        if limit is not None:
            statement = statement.limit(limit)
        return self.session.scalars(statement).all()

    def update_analysis_success(self, company: Company, analysis: EnrichedCompany) -> Company:
        company.industry = analysis.industry
        company.business_model = analysis.business_model
        company.summary = analysis.summary
        company.use_case = analysis.use_case
        company.analysis_status = "completed"
        company.analysis_error = None
        company.analyzed_at = datetime.now(timezone.utc)
        self.session.add(company)
        self.session.commit()
        self.session.refresh(company)
        return company

    def update_analysis_failure(self, company: Company, error: str) -> Company:
        company.analysis_status = "failed"
        company.analysis_error = error
        company.analyzed_at = datetime.now(timezone.utc)
        self.session.add(company)
        self.session.commit()
        self.session.refresh(company)
        return company

    def list_all(self) -> Sequence[Company]:
        return self.session.scalars(select(Company).order_by(Company.id)).all()

    def list_filtered(
        self,
        *,
        industry: str | None = None,
        search: str | None = None,
    ) -> Sequence[Company]:
        statement = select(Company)

        if industry:
            statement = statement.where(Company.industry == industry)

        if search:
            like_pattern = f"%{search}%"
            statement = statement.where(
                or_(
                    Company.company_name.ilike(like_pattern),
                    Company.description.ilike(like_pattern),
                )
            )

        statement = statement.order_by(Company.id)
        return self.session.scalars(statement).all()

    def list_filtered_paginated(
        self,
        *,
        industry: str | None = None,
        search: str | None = None,
        offset: int = 0,
        limit: int = 10,
    ) -> tuple[Sequence[Company], int]:
        statement = select(Company)

        if industry:
            statement = statement.where(Company.industry == industry)

        if search:
            like_pattern = f"%{search}%"
            statement = statement.where(
                or_(
                    Company.company_name.ilike(like_pattern),
                    Company.description.ilike(like_pattern),
                )
            )

        count_statement = select(func.count()).select_from(statement.subquery())
        total = self.session.scalar(count_statement) or 0

        paginated_statement = statement.order_by(Company.id).offset(offset).limit(limit)
        companies = self.session.scalars(paginated_statement).all()
        return companies, total

    def get_analysis_status_counts(self) -> dict[str, int]:
        statement = select(
            func.count().label("total_companies"),
            func.sum(case((Company.analysis_status == "completed", 1), else_=0)).label("completed"),
            func.sum(case((Company.analysis_status == "pending", 1), else_=0)).label("pending"),
            func.sum(case((Company.analysis_status == "failed", 1), else_=0)).label("failed"),
        )
        row = self.session.execute(statement).one()
        return {
            "total_companies": int(row.total_companies or 0),
            "completed": int(row.completed or 0),
            "pending": int(row.pending or 0),
            "failed": int(row.failed or 0),
        }


class AnalysisCacheRepository:
    CACHE_NAMESPACE = "company-analysis:v2:multi-agent"

    def __init__(self, session: Session) -> None:
        self.session = session

    @staticmethod
    def build_description_hash(description: str, *, namespace: str | None = None) -> str:
        active_namespace = namespace or AnalysisCacheRepository.CACHE_NAMESPACE
        normalized = description.strip()
        payload = f"{active_namespace}\n{normalized}".encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def get_by_description(self, description: str) -> EnrichedCompany | None:
        description_hash = self.build_description_hash(description)
        statement = select(AnalysisCache).where(AnalysisCache.description_hash == description_hash)
        cached = self.session.scalars(statement).first()
        if cached is None:
            return None

        return EnrichedCompany(
            industry=cached.industry,
            business_model=cached.business_model,
            summary=cached.summary,
            use_case=cached.use_case,
        )

    def save(self, *, description: str, analysis: EnrichedCompany) -> AnalysisCache:
        description_hash = self.build_description_hash(description)
        statement = select(AnalysisCache).where(AnalysisCache.description_hash == description_hash)
        cached = self.session.scalars(statement).first()

        if cached is None:
            cached = AnalysisCache(description_hash=description_hash)

        cached.industry = analysis.industry
        cached.business_model = analysis.business_model
        cached.summary = analysis.summary
        cached.use_case = analysis.use_case

        self.session.add(cached)
        self.session.commit()
        self.session.refresh(cached)
        return cached
