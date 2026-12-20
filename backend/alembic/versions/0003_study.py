"""Read-only topic vectors and durable web citations."""

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("messages", sa.Column("study_sources", JSONB(), nullable=True))
    op.create_table(
        "topic_vectors",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("url", sa.String(), nullable=False, unique=True),
        sa.Column("edition", sa.String(), nullable=False),
        sa.Column("embedding", Vector(384), nullable=False),
    )


def downgrade():
    op.drop_table("topic_vectors")
    op.drop_column("messages", "study_sources")
