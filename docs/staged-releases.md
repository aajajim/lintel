# Staged releases: DEV, UAT, PROD

For a project with a production to protect.

![Three environments. A release is built once in DEV and deployed to UAT with a test book; users test and answer; after a named sign-off the same package is promoted to PROD. A hotfix goes from the production tag through UAT and back to main](../assets/staged-release.svg)

With `delivery/staged-release`, production keeps running on the last
accepted release while development continues. The package tested in UAT is
the one promoted to PROD, and schema and contract changes must keep the
previous release working.

## How users answer the acceptance tests

`/release` writes the scenarios in the users' own words and generates one
file, `uat-test-book.html`. Testers open it in any browser, with no account
and nothing to install. For each scenario they follow the steps and choose
"works", "does not work" or "could not test", add a comment, and attach
screenshots by picking a file or pasting from the clipboard. Their answers
are kept in the browser as they go. At the end they export a single results
file and send it back. A scenario marked as not working cannot be exported
without a comment. The book is available in English and French.

The returned files go in `docs/releases/<version>/results/`.
`.lintel/tools/uat_results.py` then extracts the screenshots, combines the
answers of all testers and writes `uat-summary.md`: the result per scenario
and per tester, and each failure with its comment and screenshots, which the
agent reads before proposing a fix. After fixes, a retest book contains only
the scenarios to run again. The same script, with `--require-complete`,
can gate the pipeline.

With this profile the users test a release; each plan in it has been tried
before, by you, with the same kind of page (see [Screens and test
books](screens-and-test-books.md)). `/release` may reuse those scenarios.

An agent never records a tester's answer or a sign-off.
