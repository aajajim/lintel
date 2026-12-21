---
name: release
description: Group finished changes into a release candidate, package it for UAT, and generate the test book that users will fill in. Use when development for a release is finished, in projects with the staged-release delivery profile.
---

# Release

Goal: a release candidate running in UAT, a release record, and a test book
that business users can follow and answer without help.

Change no application code in this workflow.

## Steps

1. List what is ready: plans completed, reviewed and merged since the last
   release, with their changes and acceptance criteria. Check CI, which
   runs `check --full`, is green on the main branch.
2. Agree the scope and the version number with the user. Anything not
   finished stays out or stays behind its switch.
3. Cut the branch `release/<version>` and create
   `docs/releases/<version>/release.md` from the template: scope, criteria
   covered, migrations, configuration changes, known limits.
4. Check compatibility with the release now in PROD: the previous version
   runs against the new schema; integration contracts and the reporting
   layer only add. Record what is deferred to a later release.
5. Build the package once and record its identifier in the release record.
   Deploy it to UAT through the pipeline and run the automated end-to-end
   tests there.
6. Write `docs/releases/<version>/scenarios.json`:
   - one scenario at least for every acceptance criterion in scope, and a
     few for the main existing flows, to catch regressions;
   - in the users' language and the glossary's words, with no technical
     term, table name or identifier a user never sees;
   - each with the role to sign in as, what must exist beforehand, at most
     eight steps a user can follow literally, and an expected result that
     can be observed on screen;
   - with concrete values to type, available in the UAT data;
   - including the refusals: what a role must not be able to do.
   Fields: `release`, `title`, `language` (`en` or `fr`), `environment`,
   `url`, optional `instructions`, and `scenarios`, each with `id`
   (`S-01`), `title`, `criteria` (the identifiers as written in the spec,
   `AC-n` or `AC-<AREA>-n`), `role`, `preconditions`, `steps`,
   `expected`.
7. Generate the test book:
   `python .lintel/tools/uat_book.py docs/releases/<version>`.
   Open it once and read it as a tester would.
8. Tell the user what to send to the testers and how answers come back:
   - send the single file `uat-test-book.html`; it opens in any browser
     and needs no account and no installation;
   - testers mark each scenario as working, not working or not testable,
     comment, and attach screenshots by choosing a file or pasting;
   - answers are kept in their browser as they go; at the end they export
     one results file and send it back;
   - the returned files go in `docs/releases/<version>/results/`.
9. Apply the `At release` section of every profile in
   `.lintel/profiles/`.

## Exit check

- Every criterion in scope is covered by at least one scenario.
- The package identifier in the record is the one running in UAT.
- The automated end-to-end tests pass in UAT.
- The test book opens and shows every scenario.
- No scenario contains a term that is not in the glossary or on screen.

## Then

Stop. When results files have come back, start a fresh session and run the
`accept` workflow.
