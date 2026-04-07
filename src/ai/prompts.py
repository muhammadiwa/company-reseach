from __future__ import annotations

ANALYSIS_SCHEMA_NAME = "company_analysis"

ANALYSIS_SCHEMA: dict[str, object] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "industry": {"type": "string"},
        "business_model": {"type": "string"},
        "summary": {"type": "string"},
        "use_case": {"type": "string"},
    },
    "required": ["industry", "business_model", "summary", "use_case"],
}

SYSTEM_PROMPT = """You analyze company descriptions and return JSON only.

Classify the company using the supplied description.
If the description is ambiguous or incomplete, choose the most defensible answer and keep the wording conservative.
Do not include markdown, explanations, or extra keys.
Return exactly one JSON object matching the schema.

Field guidance:
- industry: short category such as FinTech, Developer Tools, HealthTech, AI Infrastructure
- business_model: short category such as B2B SaaS, B2C Marketplace, API, Enterprise Software
- summary: one sentence, concise and factual
- use_case: one sentence describing the most plausible practical use
"""


def build_analysis_input(description: str) -> str:
    return f"Analyze this company description and return JSON only:\n\n{description}"
