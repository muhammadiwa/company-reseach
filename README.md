# Company Research Platform

Company Research Platform is a lightweight system for collecting company data, enriching it with AI-generated insights, storing the results, and exposing them through a REST API.

It is designed around a simple operational pipeline:
- collect company records from a public source
- analyze each company description with an LLM
- persist collected and enriched data in SQLite
- serve the results through a read-only API

The implementation prioritizes clarity, reviewability, and deterministic behavior over unnecessary complexity.

## What The Application Does

The platform works with company records that include:
- collected fields:
  - `company_name`
  - `website`
  - `description`
  - `source_name`
  - `source_url`
- AI-generated fields:
  - `industry`
  - `business_model`
  - `summary`
  - `use_case`

Each record also keeps operational metadata such as:
- `analysis_status`
- `analysis_error`
- `analyzed_at`
- `created_at`
- `updated_at`

## Core Capabilities

- Public-source company collection
- Multi-agent AI enrichment with structured JSON output
- Validation and normalization of AI-generated data
- Database-backed caching for repeated analysis inputs
- SQLite persistence
- REST API for list and detail access
- Operational API for collection, enrichment, and system status
- Filtering, search, and pagination on company list responses
- Retry handling for transient AI request failures
- Stable API fallback behavior for incomplete analysis records

## Architecture Overview

The application is organized into four layers.

### 1. Collection Layer

Responsible for fetching and normalizing raw company records from a public source.

Main files:
- `src/collectors/company_collector.py`
- `scripts/collect_companies.py`

### 2. AI Enrichment Layer

Responsible for turning company descriptions into structured business insights.

Main files:
- `src/ai/agents.py`
- `src/ai/prompts.py`
- `src/ai/client.py`
- `src/ai/enrichment_service.py`
- `scripts/enrich_companies.py`

### 3. Persistence Layer

Responsible for schema definition, database initialization, and data access.

Main files:
- `src/db/models.py`
- `src/db/connection.py`
- `src/db/repository.py`

### 4. API Layer

Responsible for exposing stored company data through a read-only HTTP interface.

Main files:
- `src/api/app.py`
- `src/api/routes/companies.py`
- `src/api/routes/operations.py`
- `src/api/schemas.py`
- `src/services/company_service.py`

## AI Enrichment Design

The enrichment flow takes a company description and produces:
- `industry`
- `business_model`
- `summary`
- `use_case`

The current implementation uses a multi-agent split:
- `ResearchAgent`
  - generates `industry`
  - generates `business_model`
- `SummarizationAgent`
  - generates `summary`
  - generates `use_case`

`CompanyAnalysisService` orchestrates both agents, combines their outputs into a single validated result, and stores successful outputs in the analysis cache.

The AI layer is intentionally strict:
- model output must be structured JSON
- output is validated before persistence
- business-model labels are normalized to a controlled set
- summaries are constrained to one short sentence
- failures are recorded at the row level instead of breaking the full pipeline
- repeated descriptions reuse cached analysis results instead of calling the LLM again

The cache is:
- database-backed
- keyed by a versioned hash of the normalized description
- designed to avoid reusing stale results across major analysis-strategy changes

Supported business-model categories include:
- `B2B`
- `B2C`
- `SaaS`
- `Marketplace`
- `API`
- `Enterprise Software`
- `B2B SaaS`
- `B2C SaaS`
- `B2B Marketplace`
- `B2C Marketplace`

Additional implementation notes are documented in:
- `docs/ai-analysis-notes.md`

## Technology Stack

- Python 3.11
- FastAPI
- SQLAlchemy
- SQLite
- Pydantic
- OpenAI Responses API
- Pytest

## Project Structure

```text
.
|-- AGENTS.md
|-- README.md
|-- .env.example
|-- docs/
|   `-- ai-analysis-notes.md
|-- scripts/
|   |-- collect_companies.py
|   `-- enrich_companies.py
|-- src/
|   |-- config.py
|   |-- main.py
|   |-- ai/
|   |   |-- agents.py
|   |   |-- client.py
|   |   |-- enrichment_service.py
|   |   `-- prompts.py
|   |-- api/
|   |   |-- app.py
|   |   |-- schemas.py
|   |   `-- routes/
|   |       |-- companies.py
|   |       `-- operations.py
|   |-- collectors/
|   |   `-- company_collector.py
|   |-- db/
|   |   |-- connection.py
|   |   |-- models.py
|   |   `-- repository.py
|   |-- schemas/
|   |   |-- analysis_agents.py
|   |   |-- collected_company.py
|   |   `-- enriched_company.py
|   `-- services/
|       |-- collection_service.py
|       |-- company_service.py
|       `-- enrichment_run_service.py
`-- tests/
    |-- test_api.py
    |-- test_collection.py
    |-- test_enrichment.py
    |-- test_health.py
    |-- test_operations_api.py
    |-- test_pipeline.py
    `-- test_repository.py
```

## Configuration

The application reads configuration from environment variables.

Required values:
- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `DATABASE_URL`
- `COMPANY_SOURCE_URL`
- `COLLECTION_LIMIT`
- `LOG_LEVEL`

Example:

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-5-mini
DATABASE_URL=sqlite:///./company_research.db
COMPANY_SOURCE_URL=https://yc-oss.github.io/api/companies/top.json
COLLECTION_LIMIT=10
LOG_LEVEL=INFO
```

## Setup

### 1. Install dependencies

```bash
pip install -e .[dev]
```

### 2. Configure environment

Create `.env` from `.env.example` and set your OpenAI API key.

### 3. Collect company data

```bash
python scripts/collect_companies.py
```

### 4. Run AI enrichment

```bash
python scripts/enrich_companies.py
```

### 5. Start the API

```bash
uvicorn src.api.app:app --reload
```

## API Reference

### `GET /health`

Simple service health check.

Response:

```json
{
  "success": true,
  "message": "Service is healthy.",
  "data": {
    "status": "ok"
  }
}
```

### `GET /companies`

Returns a paginated list view of companies with their main AI-generated insights.

Supported query params:
- `industry`
- `search`
- `page`
- `limit`

Behavior:
- `industry` filters by the stored `industry` field
- `search` matches against `company_name` and `description` case-insensitively
- filtering and search are applied before pagination
- `page` defaults to `1`
- `limit` defaults to `10` and is capped at `50`

Example response:

```json
{
  "success": true,
  "message": "Companies retrieved successfully.",
  "data": [
    {
      "id": 1,
      "company_name": "PlanGrid",
      "industry": "Construction Tech",
      "business_model": "B2B SaaS",
      "summary": "Cloud-based construction productivity platform for contractors and owners to manage blueprints, specs, photos, RFIs, and field workflows."
    }
  ],
  "meta": {
    "total": 12,
    "page": 1,
    "limit": 10,
    "has_next": true
  }
}
```

### `GET /companies/{id}`

Returns the full stored record for a specific company.

Example response:

```json
{
  "success": true,
  "message": "Company retrieved successfully.",
  "data": {
    "id": 1,
    "company_name": "PlanGrid",
    "website": "http://plangrid.com/",
    "description": "PlanGrid is the leader in construction productivity software...",
    "industry": "Construction Tech",
    "business_model": "B2B SaaS",
    "summary": "Cloud-based construction productivity platform for contractors and owners to manage blueprints, specs, photos, RFIs, and field workflows.",
    "use_case": "Contractors and construction managers use the platform on mobile and desktop to access and sync digital blueprints, track punch lists, submit RFIs, and coordinate field teams.",
    "analysis_status": "completed",
    "source_name": "Y Combinator Companies API",
    "source_url": "https://www.ycombinator.com/companies/plangrid",
    "analysis_error": null,
    "analyzed_at": "2026-04-07T07:09:18.391239",
    "created_at": "2026-04-07T07:09:11.991406",
    "updated_at": "2026-04-07T07:09:18.391239"
  }
}
```

### `GET /company/{id}`

Serves the static frontend shell for the company detail page.

This route is intentionally separate from `GET /companies/{id}` so that:
- `/company/{id}` is used for browser navigation and the detail UI
- `/companies/{id}` remains a JSON-only API endpoint for frontend data fetching

### `POST /operations/collect`

Runs the collection workflow and stores newly discovered companies.

Request body is optional. Supported field:
- `limit`
  - overrides how many collected records are processed for that run
  - minimum `1`
  - maximum `50`

Example response:

```json
{
  "success": true,
  "message": "Collection completed successfully.",
  "data": {
    "collected": 10,
    "inserted": 4,
    "skipped": 6
  }
}
```

### `POST /operations/enrich`

Runs AI enrichment for companies that are currently pending or failed.

Example response:

```json
{
  "success": true,
  "message": "Enrichment completed successfully.",
  "data": {
    "processed": 8,
    "completed": 7,
    "failed": 1
  }
}
```

### `GET /operations/status`

Returns a summary of the current dataset and analysis states.

Example response:

```json
{
  "success": true,
  "message": "Operations status retrieved successfully.",
  "data": {
    "total_companies": 12,
    "completed": 9,
    "pending": 2,
    "failed": 1
  }
}
```

## Error Handling

### Company not found

```json
{
  "success": false,
  "message": "Resource not found.",
  "error": {
    "code": "not_found",
    "detail": "Company with id 9999 was not found"
  }
}
```

Status:
- `404`

### Invalid company id

```json
{
  "success": false,
  "message": "Validation failed.",
  "error": {
    "code": "validation_error",
    "detail": [
      {
        "type": "int_parsing",
        "loc": ["path", "company_id"],
        "msg": "Input should be a valid integer, unable to parse string as an integer",
        "input": "not-a-number"
      }
    ]
  }
}
```

Status:
- `422`

### Incomplete analysis records

If a record exists but enrichment is incomplete or failed, the API remains stable by returning fallback values in response fields instead of `null` for the main AI insight slots:
- `industry -> "Unknown"`
- `business_model -> "Unknown"`
- `summary -> "Analysis unavailable."`
- `use_case -> "Use case unavailable."`

The operational state is still visible through:
- `analysis_status`
- `analysis_error`

## Validation And Reliability

The system includes:
- schema validation for collected records
- schema validation for AI output
- independent validation for research and summarization agent outputs
- business-model normalization
- one-sentence summary enforcement
- database-backed analysis caching with versioned cache keys
- retry handling for transient OpenAI request failures
- record-level failure persistence
- API fallback behavior for incomplete analysis records
- filter-aware pagination metadata on `/companies`
- operational endpoints for collection, enrichment, and status reporting

## Testing

Run the full test suite:

```bash
python -m pytest -q
```

Coverage includes:
- collection validation
- database persistence
- enrichment behavior
- multi-agent orchestration behavior
- analysis caching behavior
- retry logic
- API success cases
- API error cases
- API pagination, filtering, and search behavior
- operational API behavior
- collect -> analyze -> save pipeline validation

Latest validated result:

```text
48 passed
```

## Design Decisions

### Why SQLite

SQLite keeps setup simple, local execution fast, and review straightforward.

### Why FastAPI

FastAPI provides a clear way to expose typed JSON endpoints with minimal boilerplate.

### Why Public API Collection

Using a public API keeps collection more deterministic and maintainable than HTML scraping for the current scope.

### Why Strict AI Output Handling

The platform does not trust model output directly. It constrains, normalizes, validates, and only then stores results.

### Why Multi-Agent Enrichment

Splitting classification and summarization keeps responsibilities narrower and makes prompt behavior easier to reason about, test, and evolve.

### Why Database-Backed Caching

Caching repeated descriptions reduces redundant LLM calls across runs and keeps the optimization available beyond a single process lifetime.

### Why Read-Only API

The application focuses on research data exposure. Write endpoints are intentionally excluded to keep scope tight and the design defensible.

## Development Workflow

Development was driven through an agentic coding workflow with Codex CLI.

The implementation process emphasized:
- requirement analysis before coding
- architecture decisions before feature work
- phased delivery
- automated verification after each major step
- fixing runtime issues discovered through live smoke tests

In practice, the workflow covered:
- project scaffolding
- database schema design
- public-source collection
- AI enrichment prompt design
- output validation and normalization
- persistence integration
- API implementation
- operational API extraction from script logic
- static frontend implementation for browsing and running operations
- end-to-end verification

## Frontend

The application includes a static frontend served directly by FastAPI at `/`.

The UI provides:
- search input
- industry filter
- page-size selector
- paginated company list
- clickable company cards that navigate to a dedicated detail page
- a company detail page at `/company/{id}`
- loading, error, and empty states
- operations panel for:
  - setting a custom collect limit
  - running collection
  - running enrichment
  - viewing current dataset status

This keeps deployment simple by avoiding a separate frontend runtime while still exposing an interactive interface for the workflow.

The company detail page is designed as a profile view rather than a dataset overview:
- a dedicated detail-page header replaces the list-page dataset hero
- the page focuses on one company's basic info, raw description, and AI insights
- frontend detail navigation is intentionally separated from the JSON API path to avoid HTML/JSON route collisions

## Notes

This repository is intentionally simple in operational design, but it is structured so that collection, enrichment, persistence, and API concerns remain clearly separated.
