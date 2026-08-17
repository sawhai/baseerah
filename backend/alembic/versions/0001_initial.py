"""Initial Baseerah schema.

Revision ID: 0001_initial
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The application also creates this schema on first startup for a zero-config local run.
    # This migration is kept for production deployments that prefer `alembic upgrade head`.
    op.create_table("categories", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name_ar", sa.String(120), nullable=False), sa.Column("name_en", sa.String(120), nullable=False), sa.Column("icon", sa.String(20)), sa.Column("color", sa.String(20)), sa.Column("order", sa.Integer()))
    op.create_table("questions", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("category_id", sa.Integer(), sa.ForeignKey("categories.id"), nullable=False), sa.Column("text_ar", sa.Text(), nullable=False), sa.Column("text_en", sa.Text()), sa.Column("type", sa.String(32)), sa.Column("options", sa.JSON()), sa.Column("correct_answer", sa.String(500), nullable=False), sa.Column("points", sa.Integer(), nullable=False), sa.Column("explanation_ar", sa.Text(), nullable=False), sa.Column("source", sa.String(500), nullable=False), sa.Column("verified", sa.Boolean(), nullable=False), sa.Column("difficulty", sa.String(32)), sa.Column("created_at", sa.DateTime()), sa.Column("updated_at", sa.DateTime()))
    op.create_table("game_sessions", sa.Column("id", sa.String(36), primary_key=True), sa.Column("room_code", sa.String(8), unique=True, nullable=False), sa.Column("status", sa.String(32)), sa.Column("mode", sa.String(32)), sa.Column("timer_seconds", sa.Integer()), sa.Column("active_team_id", sa.Integer()), sa.Column("active_question_id", sa.Integer()), sa.Column("active_double_team_id", sa.Integer()), sa.Column("question_started_at", sa.DateTime()), sa.Column("created_at", sa.DateTime()))
    op.create_table("teams", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("session_id", sa.String(36), sa.ForeignKey("game_sessions.id"), nullable=False), sa.Column("name", sa.String(80), nullable=False), sa.Column("color", sa.String(20), nullable=False), sa.Column("score", sa.Integer()), sa.Column("powerups_remaining", sa.JSON()))
    op.create_table("game_questions", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("session_id", sa.String(36), sa.ForeignKey("game_sessions.id"), nullable=False), sa.Column("question_id", sa.Integer(), sa.ForeignKey("questions.id"), nullable=False), sa.Column("category_id", sa.Integer(), sa.ForeignKey("categories.id"), nullable=False), sa.Column("points", sa.Integer(), nullable=False), sa.Column("is_answered", sa.Boolean()), sa.Column("answered_by_team_id", sa.Integer(), sa.ForeignKey("teams.id")), sa.Column("was_correct", sa.Boolean()), sa.Column("trap_placed_by", sa.Integer(), sa.ForeignKey("teams.id")), sa.UniqueConstraint("session_id", "question_id"))


def downgrade() -> None:
    op.drop_table("game_questions")
    op.drop_table("teams")
    op.drop_table("game_sessions")
    op.drop_table("questions")
    op.drop_table("categories")
