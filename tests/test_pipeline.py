from __future__ import annotations

from pathlib import Path

from sqlalchemy.orm import Session

from src.ai.client import LLMClient
from src.ai.enrichment_service import CompanyAnalysisService
from src.collectors.company_collector import CompanyCollector
from src.db.connection import create_db_engine, init_db
from src.db.repository import AnalysisCacheRepository, CompanyCreate, CompanyRepository


class FakeLLMClient(LLMClient):
    def __init__(self, responses: list[dict[str, object]]) -> None:
        self.responses = responses
        self.calls = 0

    def generate_structured_output(
        self,
        *,
        system_prompt: str,
        user_input: str,
        schema_name: str,
        schema: dict[str, object],
    ) -> dict[str, object]:
        self.calls += 1
        return self.responses.pop(0)


def sample_collection_payload() -> list[dict[str, object]]:
    return [
        {
            "name": "PlanGrid",
            "website": "https://plangrid.com",
            "one_liner": "Construction productivity platform.",
            "long_description": "PlanGrid provides construction productivity software for contractors and field teams.",
            "slug": "plangrid",
        },
        {
            "name": "Gusto",
            "website": "https://gusto.com",
            "one_liner": "Payroll and HR tools.",
            "long_description": "Gusto provides payroll, benefits, and HR tools for businesses.",
            "slug": "gusto",
        },
        {
            "name": "Matterport",
            "website": "https://matterport.com",
            "one_liner": "3D digital twin platform.",
            "long_description": "Matterport offers hardware and software for capturing and sharing 3D digital twins of real-world spaces.",
            "slug": "matterport",
        },
    ]


def test_collect_analyze_and_save_pipeline(tmp_path: Path) -> None:
    database_path = tmp_path / "pipeline.db"
    engine = create_db_engine(f"sqlite:///{database_path}")
    init_db(engine)

    collector = CompanyCollector(collection_limit=3)
    collector._fetch_records = sample_collection_payload  # type: ignore[method-assign]
    service = CompanyAnalysisService(
        FakeLLMClient(
            responses=[
                {
                    "industry": "Construction Tech",
                    "business_model": "B2B SaaS",
                },
                {
                    "summary": "Provides construction productivity software for project teams.",
                    "use_case": "Construction teams use it to manage plans and field coordination.",
                },
                {
                    "industry": "HR Tech",
                    "business_model": "B2B SaaS",
                },
                {
                    "summary": "Provides payroll and HR software for businesses.",
                    "use_case": "Businesses use it to run payroll and administer benefits.",
                },
                {
                    "industry": "3D Visualization",
                    "business_model": "B2B SaaS",
                },
                {
                    "summary": "Provides tools to create and share 3D digital twins of physical spaces.",
                    "use_case": "Real estate and construction teams use it for virtual tours and site documentation.",
                },
            ]
        )
    )

    with Session(engine) as session:
        repository = CompanyRepository(session)

        for collected in collector.collect():
            repository.create(
                CompanyCreate(
                    company_name=collected.company_name,
                    website=str(collected.website) if collected.website else None,
                    description=collected.description,
                    source_name=collected.source_name,
                    source_url=collected.source_url,
                )
            )

        pending_companies = repository.list_pending_analysis()
        assert len(pending_companies) == 3

        for company in pending_companies:
            result = service.analyze_description(company.description)
            assert result.analysis is not None
            repository.update_analysis_success(company, result.analysis)

        stored_companies = repository.list_all()

    assert len(stored_companies) == 3
    assert all(company.industry for company in stored_companies)
    assert all(company.business_model for company in stored_companies)
    assert all(company.summary for company in stored_companies)
    assert all(company.use_case for company in stored_companies)
    assert all(company.analysis_status == "completed" for company in stored_companies)
    assert all(company.analysis_error is None for company in stored_companies)
    assert all(company.analyzed_at is not None for company in stored_companies)


def test_failed_analysis_is_saved_without_breaking_record(tmp_path: Path) -> None:
    database_path = tmp_path / "pipeline_failure.db"
    engine = create_db_engine(f"sqlite:///{database_path}")
    init_db(engine)

    with Session(engine) as session:
        repository = CompanyRepository(session)
        company = repository.create(
            CompanyCreate(
                company_name="Ambiguous Co",
                description="AI",
                source_name="Test Source",
                source_url="https://example.com/ambiguous",
            )
        )

        repository.update_analysis_failure(
            company, "company description is too short to analyze reliably"
        )

        fetched = repository.get_by_id(company.id)

    assert fetched is not None
    assert fetched.analysis_status == "failed"
    assert fetched.analysis_error == "company description is too short to analyze reliably"
    assert fetched.industry is None
    assert fetched.business_model is None
    assert fetched.summary is None
    assert fetched.use_case is None


def test_analysis_cache_prevents_duplicate_ai_calls_and_preserves_data_consistency(tmp_path: Path) -> None:
    database_path = tmp_path / "pipeline_cache.db"
    engine = create_db_engine(f"sqlite:///{database_path}")
    init_db(engine)
    client = FakeLLMClient(
        responses=[
            {
                "industry": "Developer Tools",
                "business_model": "B2B SaaS",
            },
            {
                "summary": "Provides developer tooling for software teams.",
                "use_case": "Software teams use it to improve engineering workflows.",
            }
        ]
    )
    description = "Provides developer tooling for software teams and engineering workflows."

    with Session(engine) as session:
        repository = CompanyRepository(session)
        cache_repository = AnalysisCacheRepository(session)
        service = CompanyAnalysisService(client, cache_repository=cache_repository)

        company_one = repository.create(
            CompanyCreate(
                company_name="DevTools One",
                description=description,
                source_name="Test Source",
                source_url="https://example.com/devtools-one",
            )
        )
        company_two = repository.create(
            CompanyCreate(
                company_name="DevTools Two",
                description=f"  {description}  ",
                source_name="Test Source",
                source_url="https://example.com/devtools-two",
            )
        )

        first_result = service.analyze_description(company_one.description)
        second_result = service.analyze_description(company_two.description)

        assert first_result.analysis is not None
        assert second_result.analysis is not None
        repository.update_analysis_success(company_one, first_result.analysis)
        repository.update_analysis_success(company_two, second_result.analysis)

        stored_companies = repository.list_all()
        cached_analysis = cache_repository.get_by_description(description)

    assert client.calls == 2
    assert second_result.cached is True
    assert cached_analysis is not None
    assert len(stored_companies) == 2
    assert all(company.analysis_status == "completed" for company in stored_companies)
    assert all(company.analysis_error is None for company in stored_companies)
    assert stored_companies[0].industry == stored_companies[1].industry
    assert stored_companies[0].business_model == stored_companies[1].business_model
    assert stored_companies[0].summary == stored_companies[1].summary
    assert stored_companies[0].use_case == stored_companies[1].use_case
