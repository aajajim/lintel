#!/bin/sh
# Runs once, when the database is first created. The owner role migrates; the
# application connects as `app`, which each migration grants what it needs.
set -eu
psql -v ON_ERROR_STOP=1 -v password="$APP_DB_PASSWORD" -U "$POSTGRES_USER" -d "$POSTGRES_DB" <<'SQL'
CREATE ROLE app LOGIN PASSWORD :'password';
SQL
