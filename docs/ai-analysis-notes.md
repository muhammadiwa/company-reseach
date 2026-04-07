# AI Analysis Notes

## Goal

Step 2 requires an AI agent that takes a company description and returns structured insights for:
- `industry`
- `business_model`
- `summary`
- `use_case`

## Prompt Design

The prompt was designed around two constraints:
- output must be JSON only
- the response must map directly into stored database fields

To make the output stable, the implementation uses:
- a dedicated system prompt
- a JSON schema
- strict output validation after the model response

The business model field is constrained to requirement-style categories:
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

## Refinement Decisions

The prompt and validation were tightened based on likely failure modes:
- missing descriptions are rejected before calling the model
- very short descriptions are treated as too ambiguous to analyze reliably
- invalid JSON or malformed fields are rejected
- `summary` is required to be exactly one sentence
- `business_model` is required to fit a controlled category set instead of free text

This keeps the stored output more consistent and closer to the wording in the test brief.

## Edge Cases Handled

- Missing description: fail cleanly with `analysis_status = failed`
- Too-short description: fail cleanly with a specific error
- Invalid model output: rejected by schema validation
- Unsupported business model label: rejected by validation
- Multi-sentence summary: rejected by validation

## Validation Strategy

The model is not trusted blindly.

Every analysis result must pass:
- required-key validation
- non-empty string validation
- business-model category validation
- one-sentence summary validation
- field-length limits

Only validated outputs should be stored in the database.
