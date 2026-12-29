"""Create the items table and let the application role use it."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "items",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "name = btrim(name) AND length(name) BETWEEN 1 AND 100", name="items_name"
        ),
    )
    op.execute("GRANT SELECT, INSERT ON items TO app")


def downgrade() -> None:
    op.drop_table("items")
