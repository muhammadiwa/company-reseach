# AGENTS.md

## Project Goal

Build a small AI-powered company research platform that:
- collects company or startup data for at least 10 companies
- analyzes each company with an LLM
- stores collected and AI-generated fields in a database
- exposes the results through a REST API

The required AI-generated fields are:
- `industry`
- `business_model`
- `summary`
- `use_case`

The required API endpoints are:
- `GET /companies`
- `GET /companies/{id}`

This repository is a hiring-test project. The priority is a complete, reviewable, defensible implementation, not production-scale complexity.

## Architecture Rules

- Keep the system small and easy to explain.
- Separate concerns clearly:
  - data collection
  - AI analysis
  - database persistence
  - API serving
- Prefer a linear pipeline over autonomous multi-agent complexity.
- Treat the database as the source of truth for API responses.
- Do not make live LLM calls inside API request handlers.
- Store collected data before enrichment so raw work is never lost.
- Validate AI outputs before writing them to the database.
- Handle failures at the record level where possible.
- Prefer deterministic, explicit control flow over implicit magic.
- Choose the simplest stack that satisfies the requirements.

## Folder Structure

Use a structure close to the following:

```text
.
|-- AGENTS.md
|-- README.md
|-- .env.example
|-- docs/
|   |-- architecture.md
|   |-- workflow-evidence.md
|   `-- verification.md
|-- src/
|   |-- config.py
|   |-- main.py
|   |-- collectors/
|   |   `-- company_collector.py
|   |-- ai/
|   |   |-- client.py
|   |   |-- prompts.py
|   |   `-- enrichment_service.py
|   |-- db/
|   |   |-- connection.py
|   |   |-- models.py
|   |   `-- repository.py
|   |-- api/
|   |   |-- app.py
|   |   `-- routes/
|   |       `-- companies.py
|   |-- schemas/
|   |   |-- collected_company.py
|   |   `-- enriched_company.py
|   `-- services/
|       `-- company_service.py
|-- scripts/
|   |-- collect_companies.py
|   `-- enrich_companies.py
`-- tests/
    |-- test_api.py
    |-- test_enrichment.py
    `-- test_repository.py
```

Rules for structure:
- Keep collection logic out of API modules.
- Keep AI prompt and response handling out of route handlers.
- Keep database access behind a repository or persistence layer.
- Put workflow evidence and delivery notes under `docs/`.
- Do not scatter configuration reads across the codebase; centralize them.

## Configuration Rules

The following values must come from environment configuration:
- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `DATABASE_URL`
- `COMPANY_SOURCE_URL`
- `COLLECTION_LIMIT`
- `LOG_LEVEL`

Configuration rules:
- Load configuration from `.env` for local development.
- Commit `.env.example`, not `.env`.
- Do not hardcode secrets, database paths, model names, or source URLs in application code.
- Fail fast on missing required configuration.

## Coding Standards

- Prefer Python and a simple framework stack unless there is a strong reason not to.
- Keep modules focused and small.
- Use clear naming over clever abstractions.
- Avoid premature generalization and plugin-style architecture unless required.
- Add type hints where practical.
- Keep functions single-purpose.
- Avoid hidden side effects.
- Prefer explicit data contracts and schema validation.
- Write code that is easy to review under time pressure.
- Keep logging useful but not noisy.
- Do not add infrastructure that the assignment does not require.

Style guidance:
- Prefer simple classes or functions over deep inheritance.
- Prefer readable branching over compact but opaque code.
- Keep comments brief and only where they add clarity.
- Remove dead code and unused experiments before finishing.

## Data Collection Rules

- Use one primary source only unless a fallback is necessary.
- Collect at least 10 companies.
- The minimum collected fields are:
  - `company_name`
  - `website` if available
  - `description`
- Normalize external data into one internal shape before persistence.
- Reject or flag records with missing `company_name` or missing `description`.
- Deduplicate records using a practical rule such as company name or source URL.
- Record the source URL and collection timestamp where possible.
- Keep the collector isolated so the source can be changed without touching the API or AI modules.

## AI Integration Rules

- The AI layer must enrich collected companies with:
  - `industry`
  - `business_model`
  - `summary`
  - `use_case`
- Use a structured prompt and require structured output.
- Validate every AI response before storing it.
- Do not store malformed, empty, or obviously invalid enrichment results.
- Handle missing or weak descriptions gracefully.
- Keep prompt construction separate from the API and database layers.
- Log enrichment failures with enough context to debug them.
- Avoid repeated enrichment calls for already-enriched records unless explicitly refreshing data.
- Prefer deterministic post-processing over trusting raw model output.

Validation expectations:
- `industry` must be a short categorical value.
- `business_model` must be a short categorical or concise label.
- `summary` should be one sentence.
- `use_case` should be concise and specific enough to be useful.

## Database Rules

- Prefer SQLite unless a stronger database requirement emerges.
- Store both collected and AI-generated fields in persistent storage.
- Keep the schema aligned with the required API responses.
- Include timestamps for collection and enrichment where practical.
- Include a simple enrichment status or failure field if it improves traceability.
- Do not mix raw external response payloads into the main table unless there is a clear reason.
- Keep schema design simple and query-friendly.

Minimum expected fields:
- `id`
- `company_name`
- `website`
- `description`
- `source_name`
- `source_url`
- `industry`
- `business_model`
- `summary`
- `use_case`
- `analysis_status`
- `analysis_error`
- `analyzed_at`
- `created_at`
- `updated_at`

## API Rules

- Build a simple read-only REST API.
- Required endpoints:
  - `GET /companies`
  - `GET /companies/{id}`
- Return data from the database, not from live collection or live LLM calls.
- Use consistent JSON response shapes.
- Return appropriate error responses for missing IDs and invalid requests.
- Keep route handlers thin; move business logic into service modules.
- Do not expose internal-only error details in API responses.
- Keep pagination, filtering, or search optional unless needed later.

Endpoint expectations:
- `GET /companies` returns all companies with AI-generated insights.
- `GET /companies/{id}` returns full details for one company.

## Testing Rules

- Verify each phase before moving to the next.
- Focus tests on the critical path, not exhaustive coverage.
- Test the API endpoints required by the brief.
- Test AI response validation and malformed-output handling.
- Test repository or persistence behavior for save and fetch flows.
- Prefer deterministic tests with mocks for external API and LLM calls.
- Keep test data small and readable.
- Document any manual verification steps under `docs/`.

Minimum verification expectations:
- At least 10 companies can be collected or loaded into storage.
- Enrichment results can be generated and persisted.
- `GET /companies` works.
- `GET /companies/{id}` works.

## Documentation Rules

- Keep `README.md` aligned with the actual implementation state.
- Document:
  - how to run the system
  - architecture overview
  - how the AI enrichment works
  - assumptions and tradeoffs
  - environment configuration
- Store workflow evidence and delivery notes under `docs/`.
- Preserve agent transcript/log evidence required by the test.
- Do not claim optional features unless they are implemented and verified.

## Git And Commit Rules

- Use small, reviewable commits aligned to project phases.
- Keep commit messages descriptive and intentional.
- Do not leave unrelated generated artifacts in the repository.
- Do not rewrite history unless explicitly required.
- Ensure the repository remains understandable to a reviewer reading commit-by-commit.

Suggested commit sequence:
1. project setup and configuration
2. collection pipeline
3. database layer
4. AI enrichment layer
5. API endpoints
6. tests and verification
7. documentation and workflow evidence

## Definition Of Done

The project is done when:
- at least 10 companies have been collected
- required raw fields exist
- AI enrichment has been generated and stored
- the required API endpoints work
- configuration is environment-driven
- core flows have been tested or clearly verified
- the repository is clean and reviewable
- the README is complete and accurate
- workflow evidence is present in `docs/`

## Non-Goals

The following are not required unless time remains after the core path is complete:
- production-grade security hardening
- complex job orchestration
- distributed systems concerns
- advanced authentication and authorization
- a frontend application
- bonus features from the brief

Finish the required path first. Optional enhancements are allowed only after the minimum system is working and verified.
