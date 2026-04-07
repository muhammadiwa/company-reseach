from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.models import Company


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

    def list_all(self) -> Sequence[Company]:
        return self.session.scalars(select(Company).order_by(Company.id)).all()
