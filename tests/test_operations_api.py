from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.ai.enrichment_service import AnalysisResult
from src.api.app import app
from src.api.routes.operations import (
    get_collection_service,
    get_company_repository,
    get_enrichment_run_service,
)
from src.collectors.company_collector import CompanyCollector
from src.db.connection import create_db_engine, init_db
from src.db.repository import CompanyRepository
from src.schemas.enriched_company import EnrichedCompany
from src.services.collection_service import CollectionRunResult, CollectionService
from src.services.enrichment_run_service import EnrichmentRunResult, EnrichmentRunService


class StubCollectionService(CollectionService):
    def __init__(self, result: CollectionRunResult) -> None:
        self._result = result
        self.received_limit: int | None = None

    def run(self, *, limit: int | None = None) -> CollectionRunResult:
        self.received_limit = limit
        return self._result


class StubEnrichmentRunService(EnrichmentRunService):
    def __init__(self, result: EnrichmentRunResult) -> None:
        self._result = result

    def run(self) -> EnrichmentRunResult:
        return self._result


class StubCompanyRepository:
    def __init__(self, counts: dict[str, int]) -> None:
        self._counts = counts

    def get_analysis_status_counts(self) -> dict[str, int]:
        return self._counts


def test_post_collect_returns_operation_summary() -> None:
    stub = StubCollectionService(
        CollectionRunResult(collected=10, inserted=4, skipped=6)
    )
    app.dependency_overrides[get_collection_service] = lambda: stub
    client = TestClient(app)

    response = client.post("/operations/collect")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "message": "Collection completed successfully.",
        "data": {
            "collected": 10,
            "inserted": 4,
            "skipped": 6,
        },
    }
    assert stub.received_limit is None
    app.dependency_overrides.clear()


def test_post_collect_accepts_custom_limit() -> None:
    stub = StubCollectionService(
        CollectionRunResult(collected=5, inserted=3, skipped=2)
    )
    app.dependency_overrides[get_collection_service] = lambda: stub
    client = TestClient(app)

    response = client.post("/operations/collect", json={"limit": 5})

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "message": "Collection completed successfully.",
        "data": {
            "collected": 5,
            "inserted": 3,
            "skipped": 2,
        },
    }
    assert stub.received_limit == 5
    app.dependency_overrides.clear()


def test_post_enrich_returns_operation_summary() -> None:
    app.dependency_overrides[get_enrichment_run_service] = lambda: StubEnrichmentRunService(
        EnrichmentRunResult(processed=5, completed=4, failed=1)
    )
    client = TestClient(app)

    response = client.post("/operations/enrich")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "message": "Enrichment completed successfully.",
        "data": {
            "processed": 5,
            "completed": 4,
            "failed": 1,
        },
    }
    app.dependency_overrides.clear()


def test_get_operations_status_returns_counts() -> None:
    app.dependency_overrides[get_company_repository] = lambda: StubCompanyRepository(
        {
            "total_companies": 12,
            "completed": 9,
            "pending": 2,
            "failed": 1,
        }
    )
    client = TestClient(app)

    response = client.get("/operations/status")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "message": "Operations status retrieved successfully.",
        "data": {
            "total_companies": 12,
            "completed": 9,
            "pending": 2,
            "failed": 1,
        },
    }
    app.dependency_overrides.clear()


def test_collection_service_respects_requested_limit_above_default(tmp_path: Path) -> None:
    database_path = tmp_path / "operations_collect_limit.db"
    engine = create_db_engine(f"sqlite:///{database_path}")
    init_db(engine)

    collector = CompanyCollector(collection_limit=10)
    collector._fetch_records = lambda: [  # type: ignore[method-assign]
        {
            "name": f"Company {index}",
            "website": f"https://company-{index}.example.com",
            "one_liner": f"One liner {index}",
            "long_description": f"Long description for company {index}.",
            "slug": f"company-{index}",
        }
        for index in range(1, 21)
    ]

    with Session(engine) as session:
        service = CollectionService(CompanyRepository(session), collector=collector)
        result = service.run(limit=15)

    assert result.collected == 15
    assert result.inserted == 15
    assert result.skipped == 0
