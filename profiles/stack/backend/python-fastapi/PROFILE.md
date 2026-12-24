# Back end: Python and FastAPI

## Conventions

- Strict typing, whatever the rigor profile: every parameter, return value
  and attribute is annotated, and mypy runs in strict mode. `Any` and
  `# type: ignore` appear only with a comment giving the reason.
- Request and response shapes are Pydantic models; nothing untyped crosses
  the API boundary.
- Business logic lives in `domain` as plain Python with no framework,
  database or network import, so it can be tested without any of them.
- Docstrings in the Google style, complete enough that a caller need not
  open the function. A module says what it is for. A public function or
  method has a one-line purpose, then `Args:` with every parameter,
  `Returns:` (or `Yields:`) and `Raises:` with every exception it raises.
  A public class says what it represents, with `Attributes:` for its
  fields; a protocol also says what an implementer must guarantee. Add
  an `Example:` where the call is not self-evident. A comment gives a
  reason, never a paraphrase of the code.
- Settings come from the environment through one `config` module, the
  port and the data location included, so each git worktree can run its
  own instance beside the others.
- Structured JSON logs with a request identifier on every line, written to
  standard output and, locally, to a file under a git-ignored `var/log/`
  that an agent can read after exercising the application.
- An invariant in `docs/domain/invariants.md` that is a property of the
  data (a total equals the sum of its lines, an operation undone restores
  the state) gets a Hypothesis test in `domain`.
- Errors raised by the domain are mapped to HTTP responses in one place.

## Object model

Classes where state, identity or a boundary is involved; functions
elsewhere.

- An entity or a value of the domain is a class: a frozen dataclass for a
  value, a class with methods for an entity. It checks its own rules when
  it is created and when it changes. Domain data does not travel between
  functions as a dictionary or a bare tuple.
- Each adapter is a class. What the rest of the application may ask of it
  is declared as a `typing.Protocol` in `services`, next to the service
  that uses it.
- A service is a class. It receives its adapters through its constructor,
  typed by their protocols, so a test passes a fake without patching.
- Services are given their real adapters in one module, `wiring.py`.
- A calculation with no state stays a function. Do not wrap it in a class.
- Prefer composition. Inheritance is for a true "is a" relation, one level
  deep, and never a way to share helper code.

## Structure

```
backend/
  app/
    api/            HTTP routes, request and response schemas
    services/       use cases; orchestrate domain and adapters
    domain/         business logic and entities; pure Python
    adapters/       one package per outside system: db, storage, ...
    wiring.py       builds each service with its real adapters
    config.py
  migrations/
  tests/
```

## Layer rules

- `domain` imports nothing from `api`, `services` or `adapters`.
- `services` may import `domain`, never `adapters`: it names an adapter by
  the protocol it declares.
- `adapters` may import `domain`, to return its entities and values.
- `api` may import `services`, `wiring` and its own schemas, never
  `adapters`.
- `wiring` is the only module that builds an adapter and hands it to a
  service.
- Each outside system is reached through exactly one adapter package. Its
  client library is imported in that package and nowhere else: not in
  `domain`, `services` or `api`, and not in another adapter.

## Checks

| Check                    | Tool                                    | Required from | Needs network |
|--------------------------|-----------------------------------------|---------------|---------------|
| Style and lint           | Ruff (lint and format)                  | standard      | no |
| Strict types             | mypy `--strict`, no untyped definitions | standard      | no |
| Layer rules              | import-linter contracts                 | standard      | no |
| Tests                    | pytest                                  | standard      | no |
| API schema stays in sync | test comparing the generated schema     | standard      | no |
| Dependency audit         | pip-audit, lock file committed          | standard      | yes |
| Docstrings               | Ruff docstring rules (Google convention), and `python .lintel/tools/py_docs.py app`: every public function documents each parameter, its return value and each error raised; every class its attributes | standard | no |
| Full docstrings          | the same with `--private`: private functions and classes too | regulated | no |
| Performance targets      | timed tests on each endpoint the spec's `Quality` section gives a target for | standard | no |
| Test coverage floor      | coverage threshold in CI                | regulated     | no |
| Mutation score, changed files | mutmut on the files the change touches, against the threshold set at skeleton | regulated | no |

## At skeleton

Create the structure above, one endpoint through every layer, the error
mapping, structured logging, and one test per layer. Write the import-linter
contracts for the layer rules and prove them by breaking one.

Start the application on a port taken from the environment and write its
logs to `var/log/`; put both commands in `AGENTS.md`. Install mutmut,
choose the threshold with the user under the regulated profile, and write
the command that runs it on a list of files.

Put `python .lintel/tools/py_docs.py app` in `check` and prove it by
removing one parameter from an `Args:` section.

The one endpoint shows the object model: an entity as a class, a service
class given its adapter through `wiring.py`, the adapter's protocol, and a
service test that passes a fake adapter. Prove strict typing by removing
one annotation and seeing the check fail.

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
Follow `Object model`: a new entity or value is a class, a new outside
system gets a protocol and an adapter class, and a service never builds its
own adapter.

## At review

Check for logic in routes, framework or database imports inside `domain`,
adapters called from routes, an outside system's client library imported
outside its own adapter (another adapter included), and untyped boundaries.
Run mutmut on the changed files of `domain` and `services` and report each
surviving mutant with its line. After exercising a changed endpoint, read
`var/log/` for errors the tests did not assert on.
Against `Object model`: domain data passed as a dictionary or tuple, a
service that builds or imports a concrete adapter, an adapter with no
protocol, a class that only wraps one stateless function, inheritance used
to share code, and `Any` or `# type: ignore` without a reason.
