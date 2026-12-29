# 0040: A starter may hold working code for a profile it does not need

Date: 2026-12-29
Status: accepted

## Context

A person asked for S3 storage that works from the first day in the company
starter. The profile `storage/s3` gave rules, not code. Many applications keep
no file, and theirs should not begin with a bucket, a screen and a table to
remove. More services may follow.

## Decision

- A starter may have `with/<slot>-<profile>/`: `files/` to add, and
  `changes.patch` for the lines that differ in its own files. It is applied when
  the project is created with that profile, by `start.py` or by
  `new_project.py --with`.
- After that the code is ordinary code of the project. Nothing marks it.
- `storage/s3` in the company starter is the first one. CI creates the project
  with and without it, and takes both through every environment.
- `scripts/starter_part.py` writes a part again from a changed project, so
  nobody edits a patch by hand. A test fails when a patch no longer applies, or
  is not what the script would write.
- The local server is VersityGW: open source (Apache-2.0), maintained, 85 MB.
  It stays a setting of the project.

## Alternatives considered

- Files in every project of the starter: simpler here, but each project that
  has no file must remove them from the service, the screens and the deployment.
- Conditions inside the files, or a template language: the starter would no
  longer be an application one can run.
- A second full starter: a copy of everything, which drifts.
- Let `/skeleton` write it: possible today for any service, but each project
  would solve again the certificate, the local server and the checks.
- MinIO as the local server: its open source images are no longer published.
- Oracle and Hive at the same time: PostgreSQL is enough for now.

## Consequences

- A change to a file of the starter that a patch touches may need the part to
  be saved again. The test says so.
- Two parts that change the same lines would conflict. With a second part, CI
  must try them together.
- A project that exists already does not receive the part.
