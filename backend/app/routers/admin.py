from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import GameSession, Question

router = APIRouter(prefix="/api/admin", tags=["admin"])


def check(token: str | None):
    if get_settings().admin_token and token != get_settings().admin_token:
        raise HTTPException(403, "Admin token required")


@router.get("/analytics")
def analytics(x_admin_token: str | None = Header(default=None), db: Session = Depends(get_db)):
    check(x_admin_token)
    return {"session_count": db.scalar(select(func.count(GameSession.id))) or 0, "verified_question_count": db.scalar(select(func.count(Question.id)).where(Question.verified.is_(True))) or 0, "most_missed": []}
