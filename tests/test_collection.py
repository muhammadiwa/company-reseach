from __future__ import annotations

from typing import Any

from src.collectors.company_collector import CompanyCollector


def sample_payload() -> list[dict[str, Any]]:
    return [
        {
            "name": "Vercel",
            "website": "https://vercel.com",
            "one_liner": "Frontend cloud platform.",
            "long_description": "Provides cloud infrastructure and deployment workflows for modern frontend applications and developer teams.",
            "slug": "vercel",
        },
        {
            "name": "Supabase",
            "website": "https://supabase.com",
            "one_liner": "Open source backend platform.",
            "long_description": "Offers an open source backend platform with database, authentication, storage, and realtime features for application developers.",
            "slug": "supabase",
        },
        {
            "name": "PostHog",
            "website": "https://posthog.com",
            "one_liner": "Product analytics for engineers.",
            "long_description": "Builds product analytics, feature flags, session replay, and data tooling for engineering and product teams.",
            "slug": "posthog",
        },
        {
            "name": "Retool",
            "website": "https://retool.com",
            "one_liner": "Build internal tools fast.",
            "long_description": "Creates internal tool development software that helps teams assemble operational apps and workflows quickly.",
            "slug": "retool",
        },
        {
            "name": "Linear",
            "website": "https://linear.app",
            "one_liner": "Issue tracking for teams.",
            "long_description": "Develops issue tracking and product planning software for high-performance engineering organizations.",
            "slug": "linear",
        },
        {
            "name": "Pinecone",
            "website": "https://www.pinecone.io",
            "one_liner": "Vector database for AI.",
            "long_description": "Provides vector database infrastructure for semantic search, retrieval, and AI application development.",
            "slug": "pinecone",
        },
        {
            "name": "Cohere",
            "website": "https://cohere.com",
            "one_liner": "Enterprise language models.",
            "long_description": "Builds large language models and enterprise AI platforms for search, assistants, and content workflows.",
            "slug": "cohere",
        },
        {
            "name": "Hugging Face",
            "website": "https://huggingface.co",
            "one_liner": "Machine learning collaboration platform.",
            "long_description": "Operates a machine learning platform for model hosting, datasets, inference, and open collaboration.",
            "slug": "hugging-face",
        },
        {
            "name": "Render",
            "website": "https://render.com",
            "one_liner": "Managed cloud hosting.",
            "long_description": "Provides managed cloud hosting for web services, databases, static sites, and background jobs.",
            "slug": "render",
        },
        {
            "name": "Modal",
            "website": "https://modal.com",
            "one_liner": "Serverless compute for AI workloads.",
            "long_description": "Offers serverless compute infrastructure tailored to data, batch, and AI workloads for developers.",
            "slug": "modal",
        },
        {
            "name": "Anthropic",
            "website": "https://www.anthropic.com",
            "one_liner": "Frontier AI systems.",
            "long_description": "Develops frontier language models and AI systems focused on enterprise use and safety research.",
            "slug": "anthropic",
        },
        {
            "name": "Cursor",
            "website": None,
            "one_liner": "AI-assisted code editor.",
            "long_description": "Builds an AI-assisted code editor that helps developers generate, refactor, and navigate software projects.",
            "slug": "cursor",
        },
    ]


def test_collector_returns_minimum_ten_valid_companies() -> None:
    collector = CompanyCollector(collection_limit=10)
    collector._fetch_records = sample_payload  # type: ignore[method-assign]
    companies = collector.collect()

    assert len(companies) >= 10
    assert all(company.company_name for company in companies)
    assert all(company.description for company in companies)
    assert all(company.description.strip() for company in companies)


def test_collector_allows_missing_website() -> None:
    collector = CompanyCollector(collection_limit=12)
    collector._fetch_records = sample_payload  # type: ignore[method-assign]
    companies = collector.collect()

    assert any(company.website is None for company in companies)


def test_collector_preserves_source_metadata() -> None:
    collector = CompanyCollector(collection_limit=10)
    collector._fetch_records = sample_payload  # type: ignore[method-assign]
    companies = collector.collect()

    assert all(company.source_name == "Y Combinator Companies API" for company in companies)
    assert all(company.source_url.startswith("https://www.ycombinator.com/companies/") for company in companies)


def test_collector_skips_records_without_description() -> None:
    payload = sample_payload() + [
        {
            "name": "No Description Inc",
            "website": "https://example.com",
            "one_liner": "",
            "long_description": "",
            "slug": "no-description-inc",
        }
    ]
    collector = CompanyCollector(collection_limit=20)
    collector._fetch_records = lambda: payload  # type: ignore[method-assign]

    companies = collector.collect()

    assert all(company.company_name != "No Description Inc" for company in companies)


def test_collector_skips_invalid_records_without_failing_batch() -> None:
    payload = sample_payload() + [
        {
            "name": "",
            "website": "not-a-valid-url",
            "one_liner": "Broken row",
            "long_description": "Broken row",
            "slug": "broken-row",
        }
    ]
    collector = CompanyCollector(collection_limit=20)
    collector._fetch_records = lambda: payload  # type: ignore[method-assign]

    companies = collector.collect()

    assert len(companies) == len(sample_payload())
    assert all(company.company_name for company in companies)
