# Workflow Evidence

## Development Approach

The project was developed incrementally through an agentic workflow in Codex CLI.

The process followed a staged sequence:
1. analyze the hiring brief
2. define project rules in `AGENTS.md`
3. scaffold the application structure
4. implement database schema and persistence
5. implement company collection from a public source
6. implement AI enrichment with structured output
7. integrate enrichment into stored records
8. implement the required API endpoints
9. validate the system end to end
10. refine API behavior, retries, fallback handling, and documentation
11. add a static frontend for browsing companies
12. extract collection and enrichment flows into reusable services
13. expose operational workflows through API endpoints

## Observable Agentic Behaviors

The workflow included:
- requirement analysis before implementation
- architecture discussion before coding
- stepwise implementation with explicit approval checkpoints
- repeated test execution after each major change
- prompt refinement and output validation for AI enrichment
- live smoke checks against the API and database
- iterative fixes based on observed runtime behavior

## Examples Of Iteration

### Collection

- started with a seed-data approach
- replaced it with a public API collector for stronger alignment with the brief
- added validation for missing descriptions and missing website handling

### AI Enrichment

- started with structured JSON output and schema validation
- tightened business-model normalization to requirement-style categories
- enforced one-sentence summary behavior
- added retry handling for transient OpenAI request failures

### API

- initially exposed only health check
- added required `GET /companies` and `GET /companies/{id}`
- aligned `/companies` response shape with the brief example
- added fallback behavior for incomplete analysis records
- added response envelopes for success and error consistency
- added operational endpoints for collection, enrichment, and system status

### Frontend

- added a static FastAPI-served frontend instead of introducing a separate build pipeline
- connected the UI to filtering, search, and pagination on `/companies`
- added controls to trigger collection and enrichment from the browser
- added a status panel backed by `/operations/status`

## Human Review And Control

The implementation was not accepted as one-shot AI output.

Human review was applied to:
- architecture choices
- schema design
- prompt design
- API response shape
- business-model normalization
- documentation tone and completeness

Each phase was reviewed against the original brief and adjusted when mismatches were found.
