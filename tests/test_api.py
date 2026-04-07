from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.api.app import app
from src.api.routes.companies import get_company_service
from src.db.connection import create_db_engine, init_db
from src.db.repository import CompanyCreate, CompanyRepository
from src.services.company_service import CompanyService


def build_test_client(tmp_path: Path) -> TestClient:
    database_path = tmp_path / "api_test.db"
    engine = create_db_engine(f"sqlite:///{database_path}")
    init_db(engine)
    repository = CompanyRepository(Session(engine))

    repository.create(
        CompanyCreate(
            company_name="PlanGrid",
            website="https://plangrid.com",
            description="Construction productivity platform.",
            source_name="Y Combinator Companies API",
            source_url="https://www.ycombinator.com/companies/plangrid",
            industry="Construction Tech",
            business_model="B2B SaaS",
            summary="Provides construction productivity software for project teams.",
            use_case="Construction teams use it to manage plans and field coordination.",
            analysis_status="completed",
        )
    )
    repository.create(
        CompanyCreate(
            company_name="Gusto",
            website="https://gusto.com",
            description="Payroll and HR platform for businesses.",
            source_name="Y Combinator Companies API",
            source_url="https://www.ycombinator.com/companies/gusto",
            industry="HR Tech",
            business_model="B2B SaaS",
            summary="Provides payroll and HR software for businesses.",
            use_case="Businesses use it to run payroll and benefits operations.",
            analysis_status="completed",
        )
    )
    repository.create(
        CompanyCreate(
            company_name="Retry Pending Co",
            website=None,
            description="Description exists but analysis is unavailable right now.",
            source_name="Y Combinator Companies API",
            source_url="https://www.ycombinator.com/companies/retry-pending-co",
            industry=None,
            business_model=None,
            summary=None,
            use_case=None,
            analysis_status="failed",
            analysis_error="OpenAI API request failed due to network error",
        )
    )
    repository.session.close()

    def override_company_service() -> CompanyService:
        session = Session(engine)
        return CompanyService(CompanyRepository(session))

    app.dependency_overrides[get_company_service] = override_company_service
    return TestClient(app)


def test_get_companies_returns_all_companies(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 3
    assert set(payload[0].keys()) == {
        "id",
        "company_name",
        "industry",
        "business_model",
        "summary",
    }
    assert payload[0]["company_name"] == "PlanGrid"
    assert payload[0]["industry"] == "Construction Tech"
    assert payload[1]["company_name"] == "Gusto"
    assert payload[2]["company_name"] == "Retry Pending Co"
    assert payload[2]["industry"] == "Unknown"
    assert payload[2]["business_model"] == "Unknown"
    assert payload[2]["summary"] == "Analysis unavailable."


def test_get_companies_filters_by_industry(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies?industry=HR%20Tech")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 1
    assert payload[0]["company_name"] == "Gusto"
    assert payload[0]["industry"] == "HR Tech"


def test_get_companies_searches_company_name_and_description(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies?search=payroll")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 1
    assert payload[0]["company_name"] == "Gusto"


def test_get_companies_combines_industry_and_search(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies?industry=HR%20Tech&search=Gusto")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 1
    assert payload[0]["company_name"] == "Gusto"


def test_get_companies_returns_empty_results_when_no_match(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies?industry=FinTech&search=nonexistent")

    assert response.status_code == 200
    assert response.json() == []


def test_get_company_returns_detail(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies/1")

    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == 1
    assert payload["company_name"] == "PlanGrid"
    assert payload["source_name"] == "Y Combinator Companies API"
    assert payload["analysis_status"] == "completed"


def test_get_company_returns_fallbacks_for_missing_analysis_fields(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies/3")

    assert response.status_code == 200
    payload = response.json()
    assert payload["company_name"] == "Retry Pending Co"
    assert payload["industry"] == "Unknown"
    assert payload["business_model"] == "Unknown"
    assert payload["summary"] == "Analysis unavailable."
    assert payload["use_case"] == "Use case unavailable."
    assert payload["analysis_status"] == "failed"
    assert payload["analysis_error"] == "OpenAI API request failed due to network error"


def test_get_company_returns_404_for_missing_id(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Company with id 999 was not found"}


def test_get_company_returns_422_for_invalid_id_type(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies/not-a-number")

    assert response.status_code == 422
    payload = response.json()
    assert payload["detail"][0]["type"] == "int_parsing"
