import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Category, Question


def seed_database(db: Session, seed_path: Path) -> None:
    if not db.scalar(select(Category.id).limit(1)):
        payload = json.loads(seed_path.read_text(encoding="utf-8"))
        for category_data in payload["categories"]:
            category = Category(**{key: category_data[key] for key in ("name_ar", "name_en", "icon", "color", "order")})
            db.add(category)
            db.flush()
            for question_data in category_data.get("questions", []):
                db.add(Question(category_id=category.id, **question_data))

    # Add every source-cited question batch idempotently. This keeps fresh Docker
    # databases aligned with the local review bank without duplicating content.
    for batch_path in sorted(seed_path.parent.glob("questions_batch_*.json")):
        for question_data in json.loads(batch_path.read_text(encoding="utf-8")):
            item = question_data.copy()
            category_name = item.pop("category_name_ar")
            category_id = db.scalar(select(Category.id).where(Category.name_ar == category_name))
            exists = db.scalar(select(Question.id).where(Question.text_ar == item["text_ar"], Question.source == item["source"]))
            if category_id and not exists:
                db.add(Question(category_id=category_id, **item))
    db.commit()
