"""Runs the migrations, as the role that owns the schema (MIGRATION_DATABASE_URL)."""

from __future__ import annotations

import os

from alembic import context
from sqlalchemy import create_engine, pool

from app.adapters.db.models import Base

engine = create_engine(os.environ["MIGRATION_DATABASE_URL"], poolclass=pool.NullPool)
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        # A blocked migration gives up instead of queueing every query behind it.
        context.execute("SET LOCAL lock_timeout = '5s'")
        context.run_migrations()
