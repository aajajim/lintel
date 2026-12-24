# 0019: Code is documented so that a caller need not open it

Date: 2026-12-24
Status: accepted

## Context

From 0.10.0 the standard profile required a statement of purpose on every
module and public name; parameters, return values and errors were required
only under `regulated`. The owner's aim is stricter: a person writing
code against a function should learn its role and its parameters without
reading its body, as with the Python standard library or a user-interface
framework. Linters alone do not give that for Python: Ruff's rule on
parameters applies only when an `Args:` section already exists, and its
rules on missing `Returns:` and `Raises:` sections are preview rules.

## Decision

- From `standard`, every public function documents its purpose, each
  parameter, its return value and each error raised; every public class
  and interface its attributes. `regulated` extends this to private code.
- An example where a call is not self-evident, and a comment giving the
  reason at a critical passage, are required and judged by the reviewer;
  no tool can decide them.
- The Python profile ships `py_docs.py`, a standard-library checker of
  docstring content in the Google style. Ruff keeps presence and form.
- The front-end profiles name the ESLint JSDoc rules that require
  description, params, returns and throws on exported symbols.
- Documentation does not count towards the size of a plan (record 0016).

## Alternatives considered

- Rely on Ruff's preview rules: they may change, and still leave a
  function with no `Args:` section unreported.
- A third-party docstring checker: one more dependency for what a short
  script on the syntax tree does, and the profile can ship a script.
- Keep full documentation for `regulated` only: the cost is paid when the
  code is written, by an agent; the gain is for every later reader.

## Consequences

- More lines per function. They are not counted against the plan and
  cost an agent little; the risk is boilerplate that restates the
  signature, which the reviewer is told to reject.
- The checker verifies that something is said about each parameter, not
  that it is true. Review covers that.
- Existing code will report gaps on update: a gap to plan, like the other
  checks raised since 0.9.1.
