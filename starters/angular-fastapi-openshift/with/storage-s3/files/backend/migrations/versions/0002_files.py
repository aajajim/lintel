"""Create the table of what is known of each file. The contents are in the storage."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "files",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("content_type", sa.Text(), nullable=False),
        sa.Column("sha256", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "name = btrim(name) AND length(name) BETWEEN 1 AND 200", name="files_name"
        ),
        sa.CheckConstraint("size BETWEEN 1 AND 10485760", name="files_size"),
    )
    op.execute("GRANT SELECT, INSERT ON files TO app")


def downgrade() -> None:
    op.drop_table("files")
