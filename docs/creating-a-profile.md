# Creating a Lintel profile

A profile adds what is specific to a stack, a level of rigor, a data pattern
or a business field, without changing the core. It is a folder with two
required files.

```
my-profile/
  profile.json      what it is
  PROFILE.md        what agents must follow
  workflows/        optional: extra workflows, one folder each with SKILL.md
  agents/           optional: extra agents, tool-neutral format
  templates/        optional: files created once in the project
  tools/            optional: scripts, installed under .lintel/tools/
```

## profile.json

```json
{
  "name": "vue",
  "kind": "stack",
  "slot": "frontend",
  "version": "1.0.0",
  "summary": "Vue with TypeScript in strict mode",
  "use_when": "A web front end where the team knows Vue.",
  "requires": [],
  "conflicts": []
}
```

| Field | Meaning |
|---|---|
| `name` | Lower case, hyphens. |
| `kind` | `stack`, `rigor`, `delivery`, `pattern` or `domain`. |
| `slot` | Stack profiles only: the slot it fills, for example `frontend`, `backend`, `database`, `storage`, `auth`, `reporting`. A new slot name creates a new slot. |
| `version` | The profile's own version, recorded in each project's `.lintel/manifest.json`. |
| `summary` | One line, shown by `--list` and in the catalogue. |
| `use_when` | When to choose it. The spec workflow reads this to propose patterns. |
| `requires` | Profile ids that must also be installed. |
| `conflicts` | Profile ids that must not be. |

Two more fields are optional:

- `needs`: commands a machine must have, checked by `.lintel/tools/ready.py`,
  such as `[{"command": "node"}, {"command": "npm", "mirror": ["config", "get", "registry"]}]`.
  `mirror` holds the arguments that make the command print where packages
  come from.
- `design_systems`, for a front end: those `start.py` proposes, the usual one
  first, each with `name`, `package`, `licence` and `use_when`.

The profile's id is `<slot>/<name>` for a stack profile and `<kind>/<name>`
otherwise. A project can hold one profile per slot, exactly one rigor
profile, exactly one delivery profile, and any number of pattern and domain
profiles.

## PROFILE.md

Start with a level-one title. Then use the sections that apply:

| Section | Content |
|---|---|
| `## Conventions` | The rules to follow when writing code. Short, concrete, checkable. |
| `## Structure` | The folder layout and the allowed direction of dependencies. |
| `## Checks` | A table of checks: what is checked, the tool, and for stack profiles two more columns: `Required from`, the rigor level from which it is required (`standard` or `regulated`), and `Needs network`, `yes` or `no`. |
| `## Do not use when` | For patterns: when the cost is not worth it. |
| `## At <stage>` | What to do in addition during that workflow. |
| `## When adopted` | What to do when the profile is added to a project that is already running: baselines, migrations of existing data, what cannot be recovered. Applied by the `reprofile` workflow. |

The stages that have a hook are: `domain`, `spec`, `screens`, `integrate`, `skeleton`,
`plan`, `build`, `review`, `ship`, `triage`, `measure`, `amend`, and `release` under staged
delivery. A hook adds to a workflow; it
cannot remove a step. The test suite rejects a hook for a stage that no
workflow applies.

Write for an agent that reads the file cold:

- State what to do, not background. If a rule can be a check, name the
  check.
- Do not restate what the tool's own documentation says; point to it.
- Avoid pinning version-specific details that will age. Say "the current
  stable release" and name the decision to record.
- Keep it under two screens. Agents read every installed profile.
- In a stack profile's `Checks` table, mark `Needs network: yes` only for a
  check that must reach a service outside the machine it runs on, such as
  a vulnerability database or a shared test instance. A local container or
  a local file is `no`. Checks marked `yes` run in `check --full` only, so
  that `check` passes offline. The installer prints a note for a stack
  profile whose table has no such column, and treats its checks as `no`.
- A stack profile for a language names, in `Conventions` and in `Checks`,
  how code is documented and the tools that check it from `standard`:
  the purpose of every module, and for every public function its
  purpose, parameters, return value and errors raised; for every class
  and interface its attributes. Where the language's linters do not
  enforce all of that, the profile ships a tool that does, as the Python
  profile does with `py_docs.py`.
- A stack profile for a language names its mutation tool: a `Mutation
  score, changed files` row required from `regulated`, and a sentence in
  `At review` telling the reviewer to run it on the changed files. It
  also says how the application is started per worktree and where an
  agent reads its logs.
- A rule a profile says is enforced automatically is proved at the
  skeleton stage by breaking it once. Say in `At skeleton` which
  violation to try when the obvious one would not exercise the rule.
- A data pattern must have a `Do not use when` section, and an `At spec`
  section that scopes it to the entities named in the spec's `Data
  patterns` table (in `docs/spec.md`, or in `docs/spec/README.md` for a
  spec split by area). The test suite checks both.
- Refer to acceptance criteria by identifier without assuming a form:
  `AC-n` in a single spec, `AC-<AREA>-n` in a spec split by area.

## Workflows, agents and templates

- A workflow is `workflows/<name>/SKILL.md` with `name` and `description`
  in its frontmatter; `name` must equal the folder name and be unique across
  the core and the installed profiles.
- An agent is `agents/<name>.md` with `name`, `description` and `access`
  (`read`, `read-run` or `write`) in its frontmatter. The installer turns
  `access` into each tool's permission syntax. Do not write tool-specific
  frontmatter.
- Files under `templates/` are copied into the project at the same relative
  path, once. They belong to the project afterwards and are never
  overwritten or deleted by the installer. A template `<name>.md` is not
  created where the project keeps a folder `<name>/` instead.
- Files under `templates/on-demand/` are not created in the project. They
  are installed under `.lintel/templates/`, at the same relative path, for
  a workflow to copy when the project needs them; the core's spec-folder
  templates work this way.
- Files under `tools/` are installed in the project's `.lintel/tools/`
  and stay the framework's: they are replaced on every update and removed
  when the profile is removed. Refer to them by that path in the profile's
  text. They must be text files. `check.py`, `status.py`, `docs_check.py`, `spec_check.py`, `test_guard.py`, `stop_check.py`, `approval.py`, `change_size.py`, `risk.py`, `confined.py` and `scenarios.py` are taken by the core.

## What must not go in a profile

Nothing that belongs to one project: its glossary, its business rules, its
systems, its names. Those are produced inside the project by the `domain`
and `integrate` workflows. A domain profile holds only what is true for a
whole field and safe to share.

## Using and sharing a profile

Keep profiles anywhere, for example in their own repository, and point the
installer at the folder that contains them:

```
python scripts/install.py <project> --profile-dir ../our-profiles --add frontend/vue
```

The folder is remembered in the project's `.lintel/manifest.json`, with each
profile's version and where it came from. To propose a profile for this
repository, add it under `profiles/` and run the tests.

## Checking your profile

```
python scripts/install.py --list --profile-dir <folder>
python scripts/install.py <empty-folder> --profile-dir <folder> --profiles <id>
```

The first shows whether the manifest is valid. The second shows the files a
project receives.
