from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request

from sqlalchemy.orm import Session

from src.ai.agents import ResearchAgent, SummarizationAgent
from src.ai.client import LLMClient
from src.ai.client import OpenAIResponsesClient
from src.ai.enrichment_service import CompanyAnalysisService
from src.db.connection import create_db_engine, init_db
from src.db.repository import AnalysisCacheRepository


class FakeLLMClient(LLMClient):
    def __init__(self, responses: list[dict[str, object]] | None = None, error: str | None = None) -> None:
        self.responses = responses or []
        self.error = error
        self.calls: list[dict[str, object]] = []

    def generate_structured_output(
        self,
        *,
        system_prompt: str,
        user_input: str,
        schema_name: str,
        schema: dict[str, object],
    ) -> dict[str, object]:
        self.calls.append(
            {
                "system_prompt": system_prompt,
                "user_input": user_input,
                "schema_name": schema_name,
                "schema": schema,
            }
        )
        if self.error:
            raise RuntimeError(self.error)
        return self.responses.pop(0)


def test_analysis_service_returns_structured_output_for_multiple_companies() -> None:
    client = FakeLLMClient(
        responses=[
            {
                "industry": "Construction Software",
                "business_model": "B2B SaaS",
            },
            {
                "summary": "Provides construction productivity software for field and project teams.",
                "use_case": "Construction companies use it to manage drawings, tasks, and field collaboration.",
            },
            {
                "industry": "Payroll Software",
                "business_model": "B2B SaaS",
            },
            {
                "summary": "Provides payroll and HR software for small and mid-sized businesses.",
                "use_case": "Employers use it to run payroll, benefits, and HR operations from one system.",
            },
            {
                "industry": "Product Analytics",
                "business_model": "B2B SaaS",
            },
            {
                "summary": "Provides product analytics software for digital product teams.",
                "use_case": "Product teams use it to measure user behavior and improve product decisions.",
            },
        ]
    )
    service = CompanyAnalysisService(client)

    descriptions = [
        "PlanGrid is the leader in construction productivity software used by contractors and field teams.",
        "Gusto provides payroll, benefits, and HR tools for businesses.",
        "Amplitude helps digital product teams understand user behavior with analytics.",
    ]

    results = [service.analyze_description(description) for description in descriptions]

    assert all(result.status == "completed" for result in results)
    assert all(result.analysis is not None for result in results)
    assert results[0].analysis.industry == "Construction Software"
    assert results[1].analysis.business_model == "B2B SaaS"
    assert results[2].analysis.summary.startswith("Provides product analytics")
    assert len(client.calls) == 6


def test_research_agent_returns_industry_and_business_model() -> None:
    client = FakeLLMClient(
        responses=[
            {
                "industry": "FinTech",
                "business_model": "B2C",
            }
        ]
    )
    agent = ResearchAgent(client)

    result = agent.analyze("Provides mobile money transfers for consumers.")

    assert result.industry == "FinTech"
    assert result.business_model == "B2C"
    assert len(client.calls) == 1


def test_summarization_agent_returns_summary_and_use_case() -> None:
    client = FakeLLMClient(
        responses=[
            {
                "summary": "Provides product analytics software for digital teams.",
                "use_case": "Product teams use it to analyze user behavior and guide roadmap decisions.",
            }
        ]
    )
    agent = SummarizationAgent(client)

    result = agent.analyze("Provides product analytics software for digital product teams.")

    assert result.summary == "Provides product analytics software for digital teams."
    assert result.use_case.startswith("Product teams use it")
    assert len(client.calls) == 1


def test_analysis_service_handles_missing_description() -> None:
    service = CompanyAnalysisService(FakeLLMClient())

    result = service.analyze_description("   ")

    assert result.status == "failed"
    assert result.analysis is None
    assert result.error == "company description is missing"


def test_analysis_service_handles_too_short_description() -> None:
    service = CompanyAnalysisService(FakeLLMClient())

    result = service.analyze_description("AI tools")

    assert result.status == "failed"
    assert result.analysis is None
    assert result.error == "company description is too short to analyze reliably"


def test_analysis_service_rejects_invalid_model_output() -> None:
    client = FakeLLMClient(
        responses=[
            {
                "industry": "",
                "business_model": "B2B SaaS and Hardware",
            }
        ]
    )
    service = CompanyAnalysisService(client)

    result = service.analyze_description(
        "Provides automation software for business teams to manage workflows and tasks."
    )

    assert result.status == "failed"
    assert result.analysis is None
    assert result.error is not None


def test_analysis_service_rejects_multi_sentence_summary() -> None:
    client = FakeLLMClient(
        responses=[
            {
                "industry": "Developer Tools",
                "business_model": "SaaS",
            },
            {
                "summary": "Provides coding tools for developers. It also offers collaboration features.",
                "use_case": "Engineering teams use it to write and review code more efficiently.",
            }
        ]
    )
    service = CompanyAnalysisService(client)

    result = service.analyze_description(
        "Provides a cloud coding workspace and review tooling for software teams."
    )

    assert result.status == "failed"
    assert result.analysis is None
    assert result.error is not None


def test_analysis_service_shortens_overlong_single_sentence_summary() -> None:
    client = FakeLLMClient(
        responses=[
            {
                "industry": "Developer Tools",
                "business_model": "B2B SaaS",
            },
            {
                "summary": "Provides developer workflow automation software for engineering teams that need release controls, deployment visibility, approval workflows, audit trails, and operational reporting across large multi-service software environments.",
                "use_case": "Engineering teams use it to standardize and monitor deployment workflows.",
            }
        ]
    )
    service = CompanyAnalysisService(client)

    result = service.analyze_description(
        "Provides workflow automation software for engineering teams managing software releases."
    )

    assert result.status == "completed"
    assert result.analysis is not None
    assert len(result.analysis.summary) <= 240


def test_analysis_service_normalizes_business_model_variants() -> None:
    client = FakeLLMClient(
        responses=[
            {
                "industry": "3D Visualization",
                "business_model": "B2B SaaS and Hardware",
            },
            {
                "summary": "Provides tools to create and share 3D digital twins of physical spaces.",
                "use_case": "Real estate and construction teams use it for virtual tours and site documentation.",
            }
        ]
    )
    service = CompanyAnalysisService(client)

    result = service.analyze_description(
        "Provides hardware and software for creating digital twins of physical spaces."
    )

    assert result.status == "completed"
    assert result.analysis is not None
    assert result.analysis.business_model == "B2B SaaS"


def test_analysis_service_normalizes_requirement_adjacent_business_model_labels() -> None:
    client = FakeLLMClient(
        responses=[
            {
                "industry": "AI Infrastructure",
                "business_model": "B2B SaaS and Hardware",
            },
            {
                "summary": "Provides AI infrastructure software for technical teams.",
                "use_case": "Technical teams use it to build and deploy AI-powered applications.",
            }
        ]
    )
    service = CompanyAnalysisService(client)

    result = service.analyze_description(
        "Provides infrastructure tooling for building and deploying AI applications."
    )

    assert result.status == "completed"
    assert result.analysis is not None
    assert result.analysis.business_model == "B2B SaaS"


def test_analysis_service_surfaces_model_errors() -> None:
    service = CompanyAnalysisService(FakeLLMClient(error="model refused request"))

    result = service.analyze_description(
        "Provides AI infrastructure for enterprise document search and assistants."
    )

    assert result.status == "failed"
    assert result.analysis is None
    assert result.error == "model refused request"


def test_analysis_service_uses_cached_result_for_same_description(tmp_path: Path) -> None:
    database_path = tmp_path / "analysis_cache.db"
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

    with Session(engine) as session:
        cache_repository = AnalysisCacheRepository(session)
        service = CompanyAnalysisService(client, cache_repository=cache_repository)
        description = "Provides developer tooling for software teams and engineering workflows."

        first_result = service.analyze_description(description)
        second_result = service.analyze_description(description)
        cached_analysis = cache_repository.get_by_description(description)

    assert first_result.status == "completed"
    assert first_result.analysis is not None
    assert first_result.cached is False
    assert second_result.status == "completed"
    assert second_result.analysis is not None
    assert second_result.cached is True
    assert len(client.calls) == 2
    assert cached_analysis is not None
    assert cached_analysis.model_dump() == first_result.analysis.model_dump()


def test_analysis_cache_hash_is_stable_for_trimmed_description() -> None:
    description = "Provides AI workflow tooling for software teams."

    trimmed_hash = AnalysisCacheRepository.build_description_hash(description)
    padded_hash = AnalysisCacheRepository.build_description_hash(f"  {description}  ")

    assert trimmed_hash == padded_hash


def test_analysis_cache_hash_changes_when_cache_namespace_changes() -> None:
    description = "Provides AI workflow tooling for software teams."

    current_hash = AnalysisCacheRepository.build_description_hash(description)
    legacy_hash = AnalysisCacheRepository.build_description_hash(
        description,
        namespace="company-analysis:v1:single-agent",
    )

    assert current_hash != legacy_hash


class RetryTestClient(OpenAIResponsesClient):
    def __init__(self, outcomes: list[object]) -> None:
        super().__init__(api_key="test-key", model="test-model", max_retries=len(outcomes), retry_delay_seconds=0)
        self.outcomes = outcomes

    def _request_with_retry(self, request: Request) -> dict[str, object]:
        return super()._request_with_retry(request)

    def _perform_single_request(self, request: Request) -> dict[str, object]:
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def test_openai_client_retries_transient_network_errors() -> None:
    client = RetryTestClient(
        outcomes=[
            URLError("temporary network issue"),
            {
                "output_text": json.dumps(
                    {
                        "industry": "Developer Tools",
                        "business_model": "B2B SaaS",
                        "summary": "Provides developer tooling for software teams.",
                        "use_case": "Software teams use it to improve engineering workflows.",
                    }
                )
            },
        ]
    )

    result = client.generate_structured_output(
        system_prompt="system",
        user_input="user",
        schema_name="schema",
        schema={},
    )

    assert result["business_model"] == "B2B SaaS"


def test_openai_client_stops_on_non_retryable_http_error() -> None:
    error = HTTPError(
        url="https://api.openai.com/v1/responses",
        code=400,
        msg="Bad Request",
        hdrs=None,
        fp=BytesIO(b'{"error":"bad request"}'),
    )
    client = RetryTestClient(outcomes=[error])

    try:
        client.generate_structured_output(
            system_prompt="system",
            user_input="user",
            schema_name="schema",
            schema={},
        )
        assert False, "expected RuntimeError"
    except RuntimeError as exc:
        assert "OpenAI API request failed" in str(exc)
