import random

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from ..models import Category, Question

BOARD_POINTS = (100, 200, 300, 400, 500, 600)


def select_questions(db: Session, questions_per_category: int = 6, include_source_checked: bool = False) -> list[Question]:
    selected: list[Question] = []
    for category in db.scalars(select(Category).order_by(Category.order)).all():
        eligibility = Question.verified.is_(True)
        if include_source_checked:
            # Source-checked pilot questions have real citations; placeholders never qualify.
            eligible_review_source = and_(~Question.source.startswith("PLACEHOLDER"), ~Question.source.startswith("ARCHIVED"))
            eligibility = or_(eligibility, eligible_review_source)
        questions = list(db.scalars(select(Question).where(Question.category_id == category.id, eligibility)).all())
        random.shuffle(questions)
        by_points: dict[int, list[Question]] = {}
        for question in questions:
            by_points.setdefault(question.points, []).append(question)
        # The board has fixed score rows. Select one question for each requested
        # score so every populated board cell has a matching question.
        for points in BOARD_POINTS[:questions_per_category]:
            if candidates := by_points.get(points):
                selected.append(random.choice(candidates))
    return selected
