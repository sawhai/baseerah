from datetime import datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Enum as SqlEnum, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from .db import Base


class QuestionType(str, Enum):
    multiple_choice = "multiple_choice"
    true_false = "true_false"
    short_answer = "short_answer"


class Difficulty(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


class AgeGroup(str, Enum):
    children = "7-10"
    youth = "11-14"
    teen_adult = "15+"


class SessionStatus(str, Enum):
    lobby = "lobby"
    in_progress = "in_progress"
    finished = "finished"


class GameMode(str, Enum):
    turn_based = "turn_based"
    buzzer = "buzzer"


JsonType = JSON().with_variant(JSONB, "postgresql")


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    name_ar: Mapped[str] = mapped_column(String(120), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    icon: Mapped[str] = mapped_column(String(20), default="✦")
    color: Mapped[str] = mapped_column(String(20), default="#0f766e")
    order: Mapped[int] = mapped_column(Integer, default=0)
    questions: Mapped[list["Question"]] = relationship(back_populates="category")


class Question(Base):
    __tablename__ = "questions"
    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False)
    text_ar: Mapped[str] = mapped_column(Text, nullable=False)
    text_en: Mapped[str | None] = mapped_column(Text)
    type: Mapped[QuestionType] = mapped_column(SqlEnum(QuestionType), default=QuestionType.multiple_choice)
    options: Mapped[list[Any] | None] = mapped_column(JsonType)
    correct_answer: Mapped[str] = mapped_column(String(500), nullable=False)
    points: Mapped[int] = mapped_column(Integer, nullable=False)
    explanation_ar: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(500), nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    difficulty: Mapped[Difficulty] = mapped_column(SqlEnum(Difficulty), default=Difficulty.easy)
    age_group: Mapped[AgeGroup] = mapped_column(SqlEnum(AgeGroup, values_callable=lambda members: [member.value for member in members]), default=AgeGroup.youth, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    category: Mapped[Category] = relationship(back_populates="questions")


class GameSession(Base):
    __tablename__ = "game_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    room_code: Mapped[str] = mapped_column(String(8), unique=True, index=True, nullable=False)
    status: Mapped[SessionStatus] = mapped_column(SqlEnum(SessionStatus), default=SessionStatus.lobby)
    mode: Mapped[GameMode] = mapped_column(SqlEnum(GameMode), default=GameMode.turn_based)
    timer_seconds: Mapped[int] = mapped_column(Integer, default=30)
    active_team_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"))
    active_question_id: Mapped[int | None] = mapped_column(ForeignKey("game_questions.id"))
    active_double_team_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"))
    question_started_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    teams: Mapped[list["Team"]] = relationship(back_populates="session", foreign_keys="Team.session_id", cascade="all, delete-orphan")
    board: Mapped[list["GameQuestion"]] = relationship(back_populates="session", foreign_keys="GameQuestion.session_id", cascade="all, delete-orphan")


class Team(Base):
    __tablename__ = "teams"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("game_sessions.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    color: Mapped[str] = mapped_column(String(20), nullable=False)
    score: Mapped[int] = mapped_column(Integer, default=0)
    powerups_remaining: Mapped[dict[str, int]] = mapped_column(JsonType, default=lambda: {"fifty_fifty": 1, "trap": 1, "double_points": 1})
    session: Mapped[GameSession] = relationship(back_populates="teams", foreign_keys=[session_id])


class GameQuestion(Base):
    __tablename__ = "game_questions"
    __table_args__ = (UniqueConstraint("session_id", "question_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("game_sessions.id"), nullable=False)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), nullable=False)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False)
    points: Mapped[int] = mapped_column(Integer, nullable=False)
    is_answered: Mapped[bool] = mapped_column(Boolean, default=False)
    answered_by_team_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"))
    was_correct: Mapped[bool | None] = mapped_column(Boolean)
    trap_placed_by: Mapped[int | None] = mapped_column(ForeignKey("teams.id"))
    session: Mapped[GameSession] = relationship(back_populates="board", foreign_keys=[session_id])
    question: Mapped[Question] = relationship()
    category: Mapped[Category] = relationship()
