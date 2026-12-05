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
- Each outside system is reached through exactly one adapter package.

## Checks

| Check                    | Tool                                    | Required from |
|--------------------------|-----------------------------------------|---------------|
| Style and lint           | Ruff (lint and format)                  | standard      |
| Types                    | mypy                                    | standard      |
| Layer rules              | import-linter contracts                 | standard      |
| Tests                    | pytest                                  | standard      |
| API schema stays in sync | test comparing the generated schema     | standard      |
| Dependency audit         | pip-audit, lock file committed          | standard      |
| Strict types             | mypy `--strict`, no untyped definitions | regulated     |
| Docstrings               | Ruff docstring rules on every package, module, class and function: purpose, arguments, return value, errors raised | regulated |
| Test coverage floor      | coverage threshold in CI                | regulated     |
| Performance budget       | timed tests on the critical endpoints   | regulated     |

## At skeleton

Create the structure above, one endpoint through every layer, the error
mapping, structured logging, and one test per layer. Write the import-linter
contracts for the layer rules and prove them by breaking one.

## At build

Put new logic in `domain` first and test it there without the framework.

## At review

Check for logic in routes, framework or database imports inside `domain`,
adapters called from routes, and untyped boundaries.
