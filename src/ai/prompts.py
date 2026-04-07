from __future__ import annotations

RESEARCH_SCHEMA_NAME = "company_research_analysis"
SUMMARY_SCHEMA_NAME = "company_summary_analysis"

RESEARCH_SCHEMA: dict[str, object] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "industry": {"type": "string"},
        "business_model": {"type": "string"},
    },
    "required": ["industry", "business_model"],
}

SUMMARY_SCHEMA: dict[str, object] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "summary": {"type": "string"},
        "use_case": {"type": "string"},
    },
    "required": ["summary", "use_case"],
}

RESEARCH_SYSTEM_PROMPT = """You are a research agent that classifies companies and return JSON only.

Analyze the supplied company description.
If the description is ambiguous or incomplete, choose the most defensible answer and keep the wording conservative.
Do not include markdown, explanations, or extra keys.
Return exactly one JSON object matching the schema.

Field guidance:
- industry: short category such as FinTech, Developer Tools, HealthTech, AI Infrastructure
- business_model: choose exactly one of these values only: B2B, B2C, SaaS, Marketplace, API, Enterprise Software, B2B SaaS, B2C SaaS, B2B Marketplace, B2C Marketplace
"""

SUMMARY_SYSTEM_PROMPT = """You are a summarization agent that writes concise company insights and return JSON only.

Analyze the supplied company description.
If the description is ambiguous or incomplete, choose the most defensible answer and keep the wording conservative.
Do not include markdown, explanations, or extra keys.
Return exactly one JSON object matching the schema.

Field guidance:
- summary: exactly one short sentence, ideally under 160 characters, concise and factual
- use_case: one sentence describing the most plausible practical use
"""


def build_research_input(description: str) -> str:
    return f"Classify this company description and return JSON only:\n\n{description}"


def build_summary_input(description: str) -> str:
    return f"Summarize this company description and return JSON only:\n\n{description}"
