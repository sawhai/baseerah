import csv
import io
import json

from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import Category, Question
from ..schemas import QuestionCreate, QuestionRead

router = APIRouter(prefix="/api/questions", tags=["questions"])


def require_admin(token: str | None):
    configured = get_settings().admin_token
    if configured and token != configured:
        raise HTTPException(status_code=403, detail="Admin token required")


@router.get("", response_model=list[QuestionRead])
def list_questions(category_id: int | None = None, verified: bool | None = None, db: Session = Depends(get_db)):
    query = select(Question).order_by(Question.category_id, Question.points)
    if category_id is not None:
        query = query.where(Question.category_id == category_id)
    if verified is not None:
        query = query.where(Question.verified == verified)
    return list(db.scalars(query).all())


@router.post("", response_model=QuestionRead)
def create_question(payload: QuestionCreate, x_admin_token: str | None = Header(default=None), db: Session = Depends(get_db)):
    require_admin(x_admin_token)
    question = Question(**payload.model_dump())
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


@router.post("/import")
async def import_questions(file: UploadFile = File(...), x_admin_token: str | None = Header(default=None), db: Session = Depends(get_db)):
    require_admin(x_admin_token)
    raw = (await file.read()).decode("utf-8-sig")
    if file.filename and file.filename.lower().endswith(".csv"):
        records = list(csv.DictReader(io.StringIO(raw)))
        for record in records:
            record["category_id"] = int(record["category_id"])
            record["points"] = int(record["points"])
            record["verified"] = str(record.get("verified", "false")).lower() == "true"
            record["options"] = [item.strip() for item in record.get("options", "").split("|") if item.strip()]
    else:
        records = json.loads(raw)
    for record in records:
        record = record.copy()
        category_name_ar = record.pop("category_name_ar", None)
        if category_name_ar and "category_id" not in record:
            category_id = db.scalar(select(Category.id).where(Category.name_ar == category_name_ar))
            if not category_id:
                raise HTTPException(400, f"Unknown category: {category_name_ar}")
            record["category_id"] = category_id
        db.add(Question(**QuestionCreate.model_validate(record).model_dump()))
    db.commit()
    return {"imported": len(records)}


@router.put("/{question_id}", response_model=QuestionRead)
def update_question(question_id: int, payload: QuestionCreate, x_admin_token: str | None = Header(default=None), db: Session = Depends(get_db)):
    require_admin(x_admin_token)
    question = db.get(Question, question_id)
    if not question:
        raise HTTPException(404, "Question not found")
    for key, value in payload.model_dump().items():
        setattr(question, key, value)
    db.commit()
    db.refresh(question)
    return question


@router.delete("/{question_id}")
def delete_question(question_id: int, x_admin_token: str | None = Header(default=None), db: Session = Depends(get_db)):
    require_admin(x_admin_token)
    question = db.get(Question, question_id)
    if not question:
        raise HTTPException(404, "Question not found")
    db.delete(question)
    db.commit()
    return {"ok": True}
