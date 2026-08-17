"""Add a player age group to questions.

Revision ID: 0002_question_age_group
Revises: 0001_initial
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_question_age_group"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("questions", sa.Column("age_group", sa.String(20), nullable=False, server_default="11-14"))


def downgrade() -> None:
    op.drop_column("questions", "age_group")
