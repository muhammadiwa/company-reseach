from __future__ import annotations

from dataclasses import dataclass

from pydantic import ValidationError

from src.ai.agents import ResearchAgent, SummarizationAgent
from src.ai.client import LLMClient
from src.db.repository import AnalysisCacheRepository
from src.schemas.enriched_company import EnrichedCompany


@dataclass
class AnalysisResult:
    analysis: EnrichedCompany | None
    status: str
    error: str | None = None
    cached: bool = False


class CompanyAnalysisService:
    def __init__(
        self,
        client: LLMClient,
        cache_repository: AnalysisCacheRepository | None = None,
    ) -> None:
        self.research_agent = ResearchAgent(client)
        self.summarization_agent = SummarizationAgent(client)
        self.cache_repository = cache_repository

    def analyze_description(self, description: str | None) -> AnalysisResult:
        normalized_description = (description or "").strip()
        if not normalized_description:
            return AnalysisResult(
                analysis=None,
                status="failed",
                error="company description is missing",
            )

        if len(normalized_description) < 20:
            return AnalysisResult(
                analysis=None,
                status="failed",
                error="company description is too short to analyze reliably",
            )

        cached_analysis = self._get_cached_analysis(normalized_description)
        if cached_analysis is not None:
            return AnalysisResult(
                analysis=cached_analysis,
                status="completed",
                error=None,
                cached=True,
            )

        try:
            research_result = self.research_agent.analyze(normalized_description)
            summary_result = self.summarization_agent.analyze(normalized_description)
            analysis = EnrichedCompany(
                industry=research_result.industry,
                business_model=research_result.business_model,
                summary=summary_result.summary,
                use_case=summary_result.use_case,
            )
            self._store_cached_analysis(normalized_description, analysis)
        except (RuntimeError, ValidationError, ValueError) as exc:
            return AnalysisResult(
                analysis=None,
                status="failed",
                error=str(exc),
            )

        return AnalysisResult(analysis=analysis, status="completed", error=None)

    def _get_cached_analysis(self, normalized_description: str) -> EnrichedCompany | None:
        if self.cache_repository is None:
            return None
        return self.cache_repository.get_by_description(normalized_description)

    def _store_cached_analysis(
        self,
        normalized_description: str,
        analysis: EnrichedCompany,
    ) -> None:
        if self.cache_repository is None:
            return
        self.cache_repository.save(description=normalized_description, analysis=analysis)
