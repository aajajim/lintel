# Integration NNN: <external system>

Status: draft | approved on <date>
Owner on our side: <name>      Owner on their side: <name>

## Purpose and direction

What flows which way, triggered by what, how often.

## Interface contract

- Transport and format:
- Authentication:
- Operations, endpoints or file layout:
- Version, and how changes are announced:
- Limits (rate, size, windows):
- Test environment:
- Samples: `<path or reference>`

## Mapping

| Their field | Our term (glossary) | Type and unit | Transformation | Required |
|-------------|---------------------|---------------|----------------|----------|

Unmapped on their side:
Unmapped on our side:

## Errors

| Failure | What the system does | What the user sees | Who is alerted | Retry |
|---------|----------------------|--------------------|----------------|-------|
| Unreachable or timeout |  |  |  |  |
| Rejected by the other system |  |  |  |  |
| Partial success |  |  |  |  |
| Malformed or unexpected content |  |  |  |  |
| Duplicate |  |  |  |  |

## Idempotency

The key that identifies one exchange, and the behaviour on a repeat.

## Reconciliation

| What is compared | How | How often | On a difference |
|------------------|-----|-----------|-----------------|

## Security

Classification of the data exchanged; where credentials live; who may
trigger the exchange.

## Acceptance criteria

The criteria of the spec (`docs/spec.md`, or `docs/spec/` for a spec split
by area) that cover this integration, by identifier.
