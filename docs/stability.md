# What stays stable

From version 1.0 on, a project that uses Lintel can update without being
rewritten. This page says what that covers.

## Promised until version 2

| What | The promise |
|---|---|
| The commands: `scripts/start.py`, `scripts/install.py`, `scripts/new_project.py`, and every tool in `.lintel/tools/` | their names, subcommands, options and exit codes keep their meaning |
| The workflows and agents | their names, and what each leaves behind |
| The documents in `docs/` | their places, fields (`Status:`, `Risk:`), status words, sections and table columns |
| The identifiers | `AC-n`, `AC-<AREA>-n`, `BR-n`, `ST-n`, and the numbers of plans, changes and decisions |
| Profiles | their names, the fields of `profile.json`, and the sections `At <stage>` |
| Updating | the installer updates a project made with 0.11.2 or later, and never changes your code or documents |

A document written by an older version stays readable: a tool accepts it
without the fields that came later. New commands, options, sections and
optional fields may be added at any time.

`tests/stable.json` lists all of it, and the tests fail when something in it
disappears. `tests/test_upgrade.py` updates projects made with each released
version.

## Not promised

- The wording of the workflows and agents, and what a tool prints for people
  to read. Both improve with each evaluation.
- A stricter check. A new version may report a problem an older one missed.
  The changelog says so.
- How `status.html` looks, and the files under `.lintel/` other than the tools.
- The settings written for each coding tool: they follow the tool.
- A starter's files. They are copied once and are yours from then on.
- `evals/`, `design/`, and the functions inside the scripts.

## Version numbers

| Number | When it changes |
|---|---|
| The first | something promised here is removed or changes its meaning; the changelog says what to do |
| The second | something is added |
| The third | corrections only |

Something that will be removed is announced in the changelog at least one
minor version before.
