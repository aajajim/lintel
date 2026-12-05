# Changelog

## 0.6.0

- The framework is named Lintel.
- Released under the MIT license.
- In a project, the framework's folder is `.lintel/` (previously
  `.framework/`), with its manifest at `.lintel/manifest.json`.

## 0.5.0

- Clear separation in a project: everything the framework owns is under
  `.framework/` (lifecycle, profiles, catalogue, scripts, `manifest.json`)
  or in the tool folders; `docs/` holds only the project's documents.
  Replaces `docs/` + `framework/`, `tools/` + `framework/` and the manifest
  at the project root.
- `install.py --check` verifies the framework's files in a project without
  changing anything, for use in CI.
- Profiles ship scripts in `tools/` instead of `managed/`.
- The single overview diagram is split into four figures (lifecycle, daily
  loop, staged release, profiles), each placed in its README section.
- `design/decisions/` records the framework's own design choices; a test
  rejects project artifacts in the framework repository.

## 0.4.0

- New workflow `reprofile`: add, remove or replace a profile in a running
  project, with a `When adopted` section in profiles and a plan to close the
  gaps. Covers the move from continuous to staged delivery after a first
  release.
- Installer: `--add` of a stack slot, rigor or delivery profile replaces the
  current one.
- Data patterns are scoped per entity: `Data patterns` table in the spec,
  required by every pattern profile and checked at review.
- Continuous delivery states that a project may run locally until its first
  release.

## 0.3.0

- New profile kind `delivery`, exactly one per project:
  `delivery/continuous` (default) and `delivery/staged-release`.
- Staged release: DEV, UAT and PROD; `release`, `accept` and `hotfix`
  workflows; release record and environments templates; rules for
  backward-compatible migrations and contracts.
- Acceptance test book: a single HTML file testers fill in, with comments
  and screenshots, exporting one results file; a script that combines the
  results and extracts the screenshots.
- Profiles can ship `managed/` files, replaced on update. The commit
  trailer check moved there.

## 0.2.0

- Profiles: stack (by slot), rigor, data pattern and domain, selected at
  installation and recorded in `.framework/manifest.json`.
- Stack profiles: React, Angular, Python with FastAPI, PostgreSQL, Oracle,
  SQLite, S3-compatible storage, OpenID Connect, Power BI.
- Rigor profiles: standard and regulated. The regulated profile adds the
  `compliance` workflow, a data classification register, a release approvals
  log and a commit-trailer check.
- Data patterns: bitemporal history, append-only tables, transactional
  outbox, row-level security, catalogue-driven dynamic fields.
- New stage and workflow `domain` between Frame and Spec.
- New workflow `integrate` and a contract template for external systems.
- Installer: selection, add, remove, update; framework-owned files are
  replaced, project-owned files are never overwritten; external profile
  folders.
- Tests for the installer and the shipped files.
- The stack document `docs/stack.md` is replaced by `.framework/profiles/`.

## 0.1.0

- Lifecycle, twelve workflows, four agents, installer for Claude Code and
  Kilo Code.
