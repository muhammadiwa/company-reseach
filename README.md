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
- AI enrichment with structured JSON output
- Validation and normalization of AI-generated data
- SQLite persistence
- REST API for list and detail access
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
- `src/api/schemas.py`
- `src/services/company_service.py`

## AI Enrichment Design

The enrichment flow takes a company description and produces:
- `industry`
- `business_model`
- `summary`
- `use_case`

The AI layer is intentionally strict:
- model output must be structured JSON
- output is validated before persistence
- business-model labels are normalized to a controlled set
- summaries are constrained to one short sentence
- failures are recorded at the row level instead of breaking the full pipeline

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
|   |   |-- client.py
|   |   |-- enrichment_service.py
|   |   `-- prompts.py
|   |-- api/
|   |   |-- app.py
|   |   |-- schemas.py
|   |   `-- routes/
|   |       `-- companies.py
|   |-- collectors/
|   |   `-- company_collector.py
|   |-- db/
|   |   |-- connection.py
|   |   |-- models.py
|   |   `-- repository.py
|   |-- schemas/
|   |   |-- collected_company.py
|   |   `-- enriched_company.py
|   `-- services/
|       `-- company_service.py
`-- tests/
    |-- test_api.py
    |-- test_collection.py
    |-- test_enrichment.py
    |-- test_health.py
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
  "status": "ok"
}
```

### `GET /companies`

Returns a list view of companies with their main AI-generated insights.

Example response:

```json
[
  {
    "id": 1,
    "company_name": "PlanGrid",
    "industry": "Construction Tech",
    "business_model": "B2B SaaS",
    "summary": "Cloud-based construction productivity platform for contractors and owners to manage blueprints, specs, photos, RFIs, and field workflows."
  }
]
```

### `GET /companies/{id}`

Returns the full stored record for a specific company.

Example response:

```json
{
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
```

## Error Handling

### Company not found

```json
{
  "detail": "Company with id 9999 was not found"
}
```

Status:
- `404`

### Invalid company id

```json
{
  "detail": [
    {
      "type": "int_parsing",
      "loc": ["path", "company_id"],
      "msg": "Input should be a valid integer, unable to parse string as an integer",
      "input": "not-a-number"
    }
  ]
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
- business-model normalization
- one-sentence summary enforcement
- retry handling for transient OpenAI request failures
- record-level failure persistence
- API fallback behavior for incomplete analysis records

## Testing

Run the full test suite:

```bash
python -m pytest -q
```

Coverage includes:
- collection validation
- database persistence
- enrichment behavior
- retry logic
- API success cases
- API error cases
- collect -> analyze -> save pipeline validation

Latest validated result:

```text
26 passed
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
- end-to-end verification

## Notes

This repository is intentionally simple in operational design, but it is structured so that collection, enrichment, persistence, and API concerns remain clearly separated.
