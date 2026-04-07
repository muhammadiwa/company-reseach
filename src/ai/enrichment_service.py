from __future__ import annotations

from dataclasses import dataclass

from pydantic import ValidationError

from src.ai.client import LLMClient
from src.ai.prompts import ANALYSIS_SCHEMA, ANALYSIS_SCHEMA_NAME, SYSTEM_PROMPT, build_analysis_input
from src.schemas.enriched_company import EnrichedCompany


@dataclass
class AnalysisResult:
    analysis: EnrichedCompany | None
    status: str
    error: str | None = None


class CompanyAnalysisService:
    def __init__(self, client: LLMClient) -> None:
        self.client = client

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

        try:
            raw_output = self.client.generate_structured_output(
                system_prompt=SYSTEM_PROMPT,
                user_input=build_analysis_input(normalized_description),
                schema_name=ANALYSIS_SCHEMA_NAME,
                schema=ANALYSIS_SCHEMA,
            )
            analysis = EnrichedCompany.model_validate(raw_output)
        except (RuntimeError, ValidationError, ValueError) as exc:
            return AnalysisResult(
                analysis=None,
                status="failed",
                error=str(exc),
            )

        return AnalysisResult(analysis=analysis, status="completed", error=None)
