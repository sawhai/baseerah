from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from .models import AgeGroup, Difficulty, GameMode, QuestionType


class CategoryCreate(BaseModel):
    name_ar: str
    name_en: str
    icon: str = "✦"
    color: str = "#0f766e"
    order: int = 0


class CategoryRead(CategoryCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class QuestionCreate(BaseModel):
    category_id: int
    text_ar: str
    text_en: str | None = None
    type: QuestionType = QuestionType.multiple_choice
    options: list[Any] | None = None
    correct_answer: str
    points: int = Field(ge=100, le=600)
    explanation_ar: str
    source: str
    verified: bool = False
    difficulty: Difficulty = Difficulty.easy
    age_group: AgeGroup = AgeGroup.youth


class QuestionRead(QuestionCreate):
    id: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)


class SessionCreate(BaseModel):
    mode: GameMode = GameMode.turn_based
    questions_per_category: int = Field(default=6, ge=1, le=6)
    timer_seconds: int = Field(default=30, ge=10, le=180)


class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    color: str = "#0f766e"


class AnswerRequest(BaseModel):
    team_id: int
    answer: str


class PowerupRequest(BaseModel):
    team_id: int
    powerup: str


class TrapRequest(BaseModel):
    team_id: int
    game_question_id: int
