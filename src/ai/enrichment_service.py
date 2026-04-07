from __future__ import annotations

from dataclasses import dataclass
import re

from pydantic import ValidationError

from src.ai.client import LLMClient
from src.ai.prompts import ANALYSIS_SCHEMA, ANALYSIS_SCHEMA_NAME, SYSTEM_PROMPT, build_analysis_input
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
        self.client = client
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
            raw_output = self.client.generate_structured_output(
                system_prompt=SYSTEM_PROMPT,
                user_input=build_analysis_input(normalized_description),
                schema_name=ANALYSIS_SCHEMA_NAME,
                schema=ANALYSIS_SCHEMA,
            )
            normalized_output = self._normalize_output(raw_output)
            analysis = EnrichedCompany.model_validate(normalized_output)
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

    def _normalize_output(self, raw_output: dict[str, object]) -> dict[str, object]:
        normalized = dict(raw_output)
        summary = str(normalized.get("summary") or "").strip()
        business_model = str(normalized.get("business_model") or "").strip()

        normalized["summary"] = self._shorten_sentence(summary, limit=240)
        normalized["business_model"] = self._normalize_business_model(business_model)
        return normalized

    def _shorten_sentence(self, value: str, *, limit: int) -> str:
        compact = re.sub(r"\s+", " ", value).strip()
        if len(compact) <= limit:
            return compact

        trimmed = compact[: limit - 1].rstrip()
        if " " in trimmed:
            trimmed = trimmed.rsplit(" ", 1)[0]
        trimmed = trimmed.rstrip(" .,;:!?")
        return f"{trimmed}."

    def _normalize_business_model(self, value: str) -> str:
        normalized = re.sub(r"\s+", " ", value).strip()
        allowed_values = {
            "B2B",
            "B2C",
            "SaaS",
            "Marketplace",
            "API",
            "Enterprise Software",
            "B2B SaaS",
            "B2C SaaS",
            "B2B Marketplace",
            "B2C Marketplace",
        }
        if normalized in allowed_values:
            return normalized

        fallback_rules = [
            ("B2B Marketplace", ["b2b", "marketplace"]),
            ("B2C Marketplace", ["b2c", "marketplace"]),
            ("B2B SaaS", ["b2b", "saas"]),
            ("B2C SaaS", ["b2c", "saas"]),
            ("Enterprise Software", ["enterprise"]),
            ("Marketplace", ["marketplace"]),
            ("API", ["api"]),
            ("SaaS", ["saas"]),
            ("B2B", ["b2b"]),
            ("B2C", ["b2c"]),
        ]
        lowered = normalized.lower()
        for canonical, required_terms in fallback_rules:
            if all(term in lowered for term in required_terms):
                return canonical

        return normalized
