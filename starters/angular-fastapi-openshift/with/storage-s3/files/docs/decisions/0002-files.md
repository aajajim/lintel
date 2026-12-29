# 0002: Keep files in S3 storage, behind the service

Date: the day the project was created
Status: accepted

## Context

The project was created with the profile `storage/s3`. Files are needed on
every environment, a laptop included, and the storage of the company is not
known to the code.

## Decision

- The content of a file is in one private bucket per environment. The database
  holds its name, size, type and checksum.
- Every upload and download goes through the service, so the access rules are
  in one place and the storage needs no opening to the browsers.
- The service accepts PDF, PNG, JPEG and text up to 10 MB. It reads the type
  from the content.
- A file is always saved by the browser, never shown, so that it cannot act as
  a page of the application.
- On a laptop and in the tests the storage is
  [VersityGW](https://github.com/versity/versitygw), which is open source and
  small. The company's own replaces it by settings only.

## Alternatives considered

- Links signed by the storage: less work for the service, but the storage must
  then be open to the browsers, and each link works for whoever holds it.
- The content in the database: simple, but it grows the backups and the memory
  each request takes.

## Consequences

- A file passes through the memory of the service. For files much larger than
  10 MB, use signed links, or send the content in parts.
- When the database fails just after the storage accepted a content, that
  content stays without a record. Nobody sees it; it only takes room.
- `/health` does not ask the storage: the rest of the application works without it.

Open, for the spec to decide:

- Who may read a file. For now, whoever has the access code. With `auth/oidc`,
  record the owner.
- How long files are kept, and who deletes them. The application cannot delete.
- Whether each file must pass the company's antivirus before anyone downloads it.
- Other types and sizes: `backend/app/domain/files.py`, and the screen's own limit.
