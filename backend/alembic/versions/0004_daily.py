"""Persist daily Gemini usage independently of chats."""

import sqlalchemy as sa

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("study_accepted", sa.DateTime(timezone=True)))
    op.add_column("users", sa.Column("study_day", sa.Date()))
    op.add_column(
        "users",
        sa.Column("study_used", sa.Integer(), server_default="0", nullable=False),
    )
    op.create_table(
        "study_budgets",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("day", sa.Date(), nullable=False, unique=True),
        sa.Column("used", sa.Integer(), nullable=False),
    )


def downgrade():
    op.drop_table("study_budgets")
    for name in ("study_used", "study_day", "study_accepted"):
        op.drop_column("users", name)
