"""Preserve the scope of earlier public-passage-only consent."""

import sqlalchemy as sa

from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade():
    op.add_column("messages", sa.Column("study_query", sa.String(500)))
    op.add_column(
        "users",
        sa.Column(
            "study_questions", sa.Boolean(), server_default="false", nullable=False
        ),
    )


def downgrade():
    op.drop_column("messages", "study_query")
    op.drop_column("users", "study_questions")
