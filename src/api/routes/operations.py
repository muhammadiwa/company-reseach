from __future__ import annotations

from collections.abc import Generator

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.ai.client import OpenAIResponsesClient
from src.ai.enrichment_service import CompanyAnalysisService
from src.api.schemas import (
    CollectionOperationRequest,
    CollectionOperationData,
    CollectionOperationResponse,
    EnrichmentOperationData,
    EnrichmentOperationResponse,
    OperationsStatusData,
    OperationsStatusResponse,
)
from src.collectors.company_collector import CompanyCollector
from src.db.connection import get_session
from src.db.repository import AnalysisCacheRepository, CompanyRepository
from src.services.collection_service import CollectionService
from src.services.enrichment_run_service import EnrichmentRunService

router = APIRouter(prefix="/operations", tags=["operations"])


def get_db_session() -> Generator[Session, None, None]:
    session = get_session()
    try:
        yield session
    finally:
        session.close()


def get_collection_service(session: Session = Depends(get_db_session)) -> CollectionService:
    repository = CompanyRepository(session)
    return CollectionService(repository, collector=CompanyCollector())


def get_enrichment_run_service(
    session: Session = Depends(get_db_session),
) -> EnrichmentRunService:
    repository = CompanyRepository(session)
    cache_repository = AnalysisCacheRepository(session)
    analysis_service = CompanyAnalysisService(
        OpenAIResponsesClient(),
        cache_repository=cache_repository,
    )
    return EnrichmentRunService(repository, analysis_service)


def get_company_repository(session: Session = Depends(get_db_session)) -> CompanyRepository:
    return CompanyRepository(session)


@router.post("/collect", response_model=CollectionOperationResponse)
def run_collection(
    payload: CollectionOperationRequest | None = None,
    service: CollectionService = Depends(get_collection_service),
) -> CollectionOperationResponse:
    limit = payload.limit if payload is not None else None
    result = service.run(limit=limit)
    return CollectionOperationResponse(
        success=True,
        message="Collection completed successfully.",
        data=CollectionOperationData(
            collected=result.collected,
            inserted=result.inserted,
            skipped=result.skipped,
        ),
    )


@router.post("/enrich", response_model=EnrichmentOperationResponse)
def run_enrichment(
    service: EnrichmentRunService = Depends(get_enrichment_run_service),
) -> EnrichmentOperationResponse:
    result = service.run()
    return EnrichmentOperationResponse(
        success=True,
        message="Enrichment completed successfully.",
        data=EnrichmentOperationData(
            processed=result.processed,
            completed=result.completed,
            failed=result.failed,
        ),
    )


@router.get("/status", response_model=OperationsStatusResponse)
def get_operations_status(
    repository: CompanyRepository = Depends(get_company_repository),
) -> OperationsStatusResponse:
    counts = repository.get_analysis_status_counts()
    return OperationsStatusResponse(
        success=True,
        message="Operations status retrieved successfully.",
        data=OperationsStatusData(**counts),
    )
