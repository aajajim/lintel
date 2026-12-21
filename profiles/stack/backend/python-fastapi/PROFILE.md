# Back end: Python and FastAPI

## Conventions

- Type hints on every function signature.
- Request and response shapes are Pydantic models; nothing untyped crosses
  the API boundary.
- Business logic lives in `domain` as plain Python with no framework,
  database or network import, so it can be tested without any of them.
- Settings come from the environment through one `config` module.
- Structured JSON logs with a request identifier on every line.
- Errors raised by the domain are mapped to HTTP responses in one place.

## Structure

```
backend/
  app/
    api/            HTTP routes, request and response schemas
    services/       use cases; orchestrate domain and adapters
    domain/         business logic and entities; pure Python
    adapters/       one package per outside system: db, storage, ...
    config.py
  migrations/
  tests/
```

## Layer rules

- `domain` imports nothing from `api`, `services` or `adapters`.
- `services` may import `domain` and `adapters`.
- `api` may import `services` and its own schemas, never `adapters`.
- Each outside system is reached through exactly one adapter package. Its
  client library is imported in that package and nowhere else: not in
  `domain`, `services` or `api`, and not in another adapter.

## Checks

| Check                    | Tool                                    | Required from | Needs network |
|--------------------------|-----------------------------------------|---------------|---------------|
| Style and lint           | Ruff (lint and format)                  | standard      | no |
| Types                    | mypy                                    | standard      | no |
| Layer rules              | import-linter contracts                 | standard      | no |
| Tests                    | pytest                                  | standard      | no |
| API schema stays in sync | test comparing the generated schema     | standard      | no |
| Dependency audit         | pip-audit, lock file committed          | standard      | yes |
| Strict types             | mypy `--strict`, no untyped definitions | regulated     | no |
| Docstrings               | Ruff docstring rules on every package, module, class and function: purpose, arguments, return value, errors raised | regulated | no |
| Test coverage floor      | coverage threshold in CI                | regulated     | no |
| Performance budget       | timed tests on the critical endpoints   | regulated     | no |

## At skeleton

Create the structure above, one endpoint through every layer, the error
mapping, structured logging, and one test per layer. Write the import-linter
contracts for the layer rules and prove them by breaking one.

Write the contract for each outside system's client library with the whole
`app` package as its source and the one adapter as the only exception, so
that an adapter added later is covered without editing the contract. Prove
it by importing the library from a second adapter, not from `domain`: a
contract that lists the layers by name passes that test wrongly.

## At integrate

For each new outside system, name in the contract document the adapter
package that will own its client library. The plan that builds the
integration then carries two tasks for it: the import contract in the form
given under `At skeleton`, and its proof by a deliberate violation from
another adapter.

## At build

Put new logic in `domain` first and test it there without the framework.

## At review

Check for logic in routes, framework or database imports inside `domain`,
adapters called from routes, an outside system's client library imported
outside its own adapter (another adapter included), and untyped boundaries.
