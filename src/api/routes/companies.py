from __future__ import annotations

from collections.abc import Generator

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from src.api.schemas import CompanyDetailResponse, CompanyListResponse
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


@router.get("", response_model=CompanyListResponse)
def list_companies(
    industry: str | None = None,
    search: str | None = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
    service: CompanyService = Depends(get_company_service),
) -> CompanyListResponse:
    return service.list_companies(industry=industry, search=search, page=page, limit=limit)


@router.get("/{company_id}", response_model=CompanyDetailResponse)
def get_company(
    company_id: int,
    service: CompanyService = Depends(get_company_service),
) -> CompanyDetailResponse:
    company = service.get_company(company_id)
    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company with id {company_id} was not found",
        )
    return company
