from __future__ import annotations

import re

from src.ai.client import LLMClient
from src.ai.prompts import (
    RESEARCH_SCHEMA,
    RESEARCH_SCHEMA_NAME,
    RESEARCH_SYSTEM_PROMPT,
    SUMMARY_SCHEMA,
    SUMMARY_SCHEMA_NAME,
    SUMMARY_SYSTEM_PROMPT,
    build_research_input,
    build_summary_input,
)
from src.schemas.analysis_agents import ResearchAnalysis, SummaryAnalysis


class ResearchAgent:
    def __init__(self, client: LLMClient) -> None:
        self.client = client

    def analyze(self, description: str) -> ResearchAnalysis:
        raw_output = self.client.generate_structured_output(
            system_prompt=RESEARCH_SYSTEM_PROMPT,
            user_input=build_research_input(description),
            schema_name=RESEARCH_SCHEMA_NAME,
            schema=RESEARCH_SCHEMA,
        )
        normalized = dict(raw_output)
        business_model = str(normalized.get("business_model") or "").strip()
        normalized["business_model"] = self._normalize_business_model(business_model)
        return ResearchAnalysis.model_validate(normalized)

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


class SummarizationAgent:
    def __init__(self, client: LLMClient) -> None:
        self.client = client

    def analyze(self, description: str) -> SummaryAnalysis:
        raw_output = self.client.generate_structured_output(
            system_prompt=SUMMARY_SYSTEM_PROMPT,
            user_input=build_summary_input(description),
            schema_name=SUMMARY_SCHEMA_NAME,
            schema=SUMMARY_SCHEMA,
        )
        normalized = dict(raw_output)
        summary = str(normalized.get("summary") or "").strip()
        normalized["summary"] = self._shorten_sentence(summary, limit=240)
        return SummaryAnalysis.model_validate(normalized)

    def _shorten_sentence(self, value: str, *, limit: int) -> str:
        compact = re.sub(r"\s+", " ", value).strip()
        if len(compact) <= limit:
            return compact

        trimmed = compact[: limit - 1].rstrip()
        if " " in trimmed:
            trimmed = trimmed.rsplit(" ", 1)[0]
        trimmed = trimmed.rstrip(" .,;:!?")
        return f"{trimmed}."
