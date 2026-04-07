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

    companies = [
        CompanyCreate(
            company_name="OpenAI",
            website="https://openai.com",
            description="AI research and deployment company building foundation models and developer APIs.",
            source_name="Y Combinator Companies API",
            source_url="https://www.ycombinator.com/companies/openai",
            industry="AI",
            business_model="API",
            summary="Builds foundation models and APIs for AI applications.",
            use_case="Developers use it to build AI-powered applications and assistants.",
            analysis_status="completed",
        ),
        CompanyCreate(
            company_name="Anthropic",
            website="https://anthropic.com",
            description="AI safety and research company developing language models for enterprise and developer use.",
            source_name="Y Combinator Companies API",
            source_url="https://www.ycombinator.com/companies/anthropic",
            industry="AI",
            business_model="API",
            summary="Develops AI models for enterprise and developer workflows.",
            use_case="Teams use it to integrate advanced language models into business tools.",
            analysis_status="completed",
        ),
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
        ),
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
        ),
        CompanyCreate(
            company_name="OpenRouter",
            website="https://openrouter.ai",
            description="AI gateway platform for routing model requests across providers.",
            source_name="Y Combinator Companies API",
            source_url="https://www.ycombinator.com/companies/openrouter",
            industry="AI",
            business_model="API",
            summary="Routes model requests across multiple AI providers.",
            use_case="Developers use it to access and compare multiple LLM providers.",
            analysis_status="completed",
        ),
        CompanyCreate(
            company_name="Perplexity",
            website="https://perplexity.ai",
            description="AI-powered answer engine for web search and question answering.",
            source_name="Y Combinator Companies API",
            source_url="https://www.ycombinator.com/companies/perplexity",
            industry="AI",
            business_model="B2C",
            summary="Provides AI-powered search and question answering.",
            use_case="Users use it to research topics and get cited answers quickly.",
            analysis_status="completed",
        ),
        CompanyCreate(
            company_name="Harvey",
            website="https://harvey.ai",
            description="AI software for legal professionals and law firms.",
            source_name="Y Combinator Companies API",
            source_url="https://www.ycombinator.com/companies/harvey",
            industry="AI",
            business_model="B2B SaaS",
            summary="Builds AI software for legal workflows.",
            use_case="Legal teams use it to accelerate drafting and research tasks.",
            analysis_status="completed",
        ),
        CompanyCreate(
            company_name="Cursor",
            website="https://cursor.com",
            description="AI code editor for software developers.",
            source_name="Y Combinator Companies API",
            source_url="https://www.ycombinator.com/companies/cursor",
            industry="AI",
            business_model="B2B SaaS",
            summary="Builds an AI-assisted code editor for developers.",
            use_case="Engineers use it to write, refactor, and understand code faster.",
            analysis_status="completed",
        ),
        CompanyCreate(
            company_name="Vapi",
            website="https://vapi.ai",
            description="Developer platform for building AI voice agents and telephony workflows.",
            source_name="Y Combinator Companies API",
            source_url="https://www.ycombinator.com/companies/vapi",
            industry="AI",
            business_model="API",
            summary="Provides APIs for building AI voice agents.",
            use_case="Developers use it to create phone-based AI assistants and workflows.",
            analysis_status="completed",
        ),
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
        ),
        CompanyCreate(
            company_name="Airtable",
            website="https://airtable.com",
            description="No-code database and app builder for operational teams.",
            source_name="Y Combinator Companies API",
            source_url="https://www.ycombinator.com/companies/airtable",
            industry="Productivity",
            business_model="B2B SaaS",
            summary="Combines spreadsheets and databases for operational workflows.",
            use_case="Teams use it to manage structured workflows without custom software.",
            analysis_status="completed",
        ),
        CompanyCreate(
            company_name="Figma",
            website="https://figma.com",
            description="Collaborative design software for product teams.",
            source_name="Y Combinator Companies API",
            source_url="https://www.ycombinator.com/companies/figma",
            industry="Design Tools",
            business_model="B2B SaaS",
            summary="Provides collaborative interface design software.",
            use_case="Design and product teams use it to create and review interfaces together.",
            analysis_status="completed",
        ),
    ]

    for company in companies:
        repository.create(company)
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
    assert payload["success"] is True
    assert payload["message"] == "Companies retrieved successfully."
    assert len(payload["data"]) == 10
    assert payload["meta"] == {
        "total": 12,
        "page": 1,
        "limit": 10,
        "has_next": True,
    }
    assert set(payload["data"][0].keys()) == {
        "id",
        "company_name",
        "industry",
        "business_model",
        "summary",
    }
    assert payload["data"][0]["company_name"] == "OpenAI"


def test_get_companies_supports_pagination(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies?page=2&limit=5")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["data"]) == 5
    assert payload["meta"] == {
        "total": 12,
        "page": 2,
        "limit": 5,
        "has_next": True,
    }
    assert payload["data"][0]["company_name"] == "Perplexity"


def test_get_companies_filters_by_industry(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies?industry=AI&page=1")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["data"]) == 7
    assert payload["meta"] == {
        "total": 7,
        "page": 1,
        "limit": 10,
        "has_next": False,
    }
    assert all(item["industry"] == "AI" for item in payload["data"])


def test_get_companies_searches_company_name_and_description(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies?search=openai&page=1")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["data"]) == 1
    assert payload["meta"] == {
        "total": 1,
        "page": 1,
        "limit": 10,
        "has_next": False,
    }
    assert payload["data"][0]["company_name"] == "OpenAI"


def test_get_companies_combines_industry_and_search(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies?industry=AI&search=openai&page=1")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["data"]) == 1
    assert payload["data"][0]["company_name"] == "OpenAI"
    assert payload["meta"] == {
        "total": 1,
        "page": 1,
        "limit": 10,
        "has_next": False,
    }


def test_get_companies_returns_empty_results_when_no_match(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies?industry=FinTech&search=nonexistent")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "message": "Companies retrieved successfully.",
        "data": [],
        "meta": {
            "total": 0,
            "page": 1,
            "limit": 10,
            "has_next": False,
        },
    }


def test_get_companies_returns_empty_page_when_page_exceeds_results(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies?page=4&limit=5")

    assert response.status_code == 200
    payload = response.json()
    assert payload["data"] == []
    assert payload["meta"] == {
        "total": 12,
        "page": 4,
        "limit": 5,
        "has_next": False,
    }


def test_get_companies_rejects_page_zero(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies?page=0")

    assert response.status_code == 422
    payload = response.json()
    assert payload["success"] is False
    assert payload["message"] == "Validation failed."
    assert payload["error"]["code"] == "validation_error"
    assert payload["error"]["detail"][0]["loc"] == ["query", "page"]


def test_get_companies_rejects_limit_above_max(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies?limit=1000")

    assert response.status_code == 422
    payload = response.json()
    assert payload["success"] is False
    assert payload["message"] == "Validation failed."
    assert payload["error"]["code"] == "validation_error"
    assert payload["error"]["detail"][0]["loc"] == ["query", "limit"]


def test_get_company_returns_detail(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies/3")

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["message"] == "Company retrieved successfully."
    assert payload["data"]["id"] == 3
    assert payload["data"]["company_name"] == "PlanGrid"
    assert payload["data"]["source_name"] == "Y Combinator Companies API"
    assert payload["data"]["analysis_status"] == "completed"


def test_get_company_returns_fallbacks_for_missing_analysis_fields(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies/10")

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["data"]["company_name"] == "Retry Pending Co"
    assert payload["data"]["industry"] == "Unknown"
    assert payload["data"]["business_model"] == "Unknown"
    assert payload["data"]["summary"] == "Analysis unavailable."
    assert payload["data"]["use_case"] == "Use case unavailable."
    assert payload["data"]["analysis_status"] == "failed"
    assert payload["data"]["analysis_error"] == "OpenAI API request failed due to network error"


def test_get_company_returns_404_for_missing_id(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies/999")

    assert response.status_code == 404
    assert response.json() == {
        "success": False,
        "message": "Resource not found.",
        "error": {
            "code": "not_found",
            "detail": "Company with id 999 was not found",
        },
    }


def test_get_company_returns_422_for_invalid_id_type(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies/not-a-number")

    assert response.status_code == 422
    payload = response.json()
    assert payload["success"] is False
    assert payload["message"] == "Validation failed."
    assert payload["error"]["code"] == "validation_error"
    assert payload["error"]["detail"][0]["type"] == "int_parsing"


def test_company_detail_html_page_returns_app_shell(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/company/3", headers={"accept": "text/html"})

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert 'id="detail-view"' in response.text
    assert 'id="detail-company-name"' in response.text


def test_company_detail_html_page_handles_missing_company_in_frontend(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/company/999", headers={"accept": "text/html"})

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert 'id="detail-error-state"' in response.text


def test_get_company_with_html_accept_still_returns_json_api_response(tmp_path: Path) -> None:
    client = build_test_client(tmp_path)

    response = client.get("/companies/3", headers={"accept": "text/html"})

    assert response.status_code == 200
    assert "application/json" in response.headers["content-type"]
    payload = response.json()
    assert payload["success"] is True
    assert payload["data"]["id"] == 3
