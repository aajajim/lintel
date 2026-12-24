# 0011: Python profile: strict types from standard, and classes at the boundaries

Date: 2026-12-24
Status: accepted

## Context

The Python back-end profile asked for type hints on function signatures
and ran mypy in its default mode under `rigor/standard`; strict mode came
only with `rigor/regulated`. Default mode accepts a function with no
annotations, so on a standard project "typed" was a convention with a weak
check behind it. The profile also said nothing about how code is shaped
inside the layers. The domain was "plain Python", and an agent could write
it as functions passing dictionaries, with services importing concrete
adapters, without breaking any rule. The owner wants generated Python to
be object-oriented and strictly typed.

## Decision

- mypy `--strict` is required from `standard`. It is cheap when applied
  from the first line and expensive to add later.
- The profile gains an `Object model` section with a narrow rule: classes
  where state, identity or a boundary is involved, functions elsewhere.
  Entities and values are classes; adapters are classes behind a
  `typing.Protocol`; services are classes that receive their adapters
  through the constructor; one module, `wiring.py`, hands real adapters to
  services.
- A stateless calculation stays a function, and inheritance is not used
  to share code.
- Strict mypy enforces the typed part, including that an adapter matches
  its protocol where it is passed. The rest is checked by the reviewer
  through the profile's `At review` section.

## Alternatives considered

- "Everything is a class": produces classes that wrap one function,
  static-method holders and deep hierarchies, which are harder to read
  and to test than the functions they replace.
- Leave strict typing to `regulated`: the gap between the written
  convention and the check stays.
- A lint rule banning module-level functions in `domain`: forbids the
  pure functions the rule wants to keep.
- A dependency-injection framework: a dependency and a concept to learn
  for what one wiring module does.

## Consequences

- A project built on an earlier version of the profile gets new mypy
  errors on update. They are a gap to plan, not a reason to relax the
  check.
- `services` no longer builds adapters. Existing code that does is a
  finding at the next review, not a failing check.
- Part of the object model rests on review, not on a tool. The skeleton's
  one endpoint is the worked example builders copy.
