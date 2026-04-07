from __future__ import annotations

from collections.abc import Generator

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.api.schemas import CompanyDetail, CompanyListItem
from src.db.connection import get_session
from src.db.repository import CompanyRepository
from src.services.company_service import CompanyService

router = APIRouter(prefix="/companies", tags=["companies"])


def get_db_session() -> Generator[Session, None, None]:
    session = get_session()
    try:
        yield session
    finally:
        session.close()


def get_company_service(session: Session = Depends(get_db_session)) -> CompanyService:
    repository = CompanyRepository(session)
    return CompanyService(repository)


@router.get("", response_model=list[CompanyListItem])
def list_companies(service: CompanyService = Depends(get_company_service)) -> list[CompanyListItem]:
    companies = service.list_companies()
    return [CompanyListItem.model_validate(company) for company in companies]


@router.get("/{company_id}", response_model=CompanyDetail)
def get_company(company_id: int, service: CompanyService = Depends(get_company_service)) -> CompanyDetail:
    company = service.get_company(company_id)
    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company with id {company_id} was not found",
        )
    return CompanyDetail.model_validate(company)
