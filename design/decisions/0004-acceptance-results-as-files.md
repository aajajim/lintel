# 0004: Testers answer in a single HTML file and return a results file

Date: 2026-12-05
Status: accepted

## Context

Business users must be able to answer acceptance scenarios, explain
failures and attach screenshots. They have no access to the repository or
to the coding tools, and the framework cannot assume a ticketing system or
a server.

## Decision

The `release` workflow generates one self-contained HTML test book. Testers
answer in their browser, where answers are kept locally, and export one
JSON file that includes their screenshots. A script combines the returned
files, extracts the images and writes a summary the agent reads. An agent
never records an answer or a sign-off.

## Alternatives considered

- A hosted form or web application: needs a server, accounts and
  maintenance.
- A spreadsheet: no screenshots attached to a scenario, and free-form
  answers that are hard to combine.
- An issue tracker: depends on the organisation's tool.

## Consequences

- Answers are lost if a tester clears browser data before exporting.
- Someone must place the returned files in the release folder.
- An adapter for a ticketing system could replace the file exchange later
  without changing the workflows.
