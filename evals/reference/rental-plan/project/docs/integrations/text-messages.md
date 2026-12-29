# Contract: text messages

Status: approved on 2025-09-09

`POST /messages` with number, language and text of at most 160 characters.
Answers with an identifier; delivery is reported by callback within minutes.
A number that asked to stop answers `403`: record it and do not try again.
