from datetime import datetime, timezone
import random
import string

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Category, GameMode, GameQuestion, GameSession, Question, SessionStatus, Team
from ..schemas import AnswerRequest, PowerupRequest, SessionCreate, TeamCreate, TrapRequest
from ..services.game_engine import remaining_options, score_answer
from ..services.question_selector import select_questions

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


def unique_room_code(db: Session) -> str:
    for _ in range(20):
        code = "".join(random.choices(string.ascii_uppercase, k=5))
        if not db.scalar(select(GameSession.id).where(GameSession.room_code == code)):
            return code
    raise HTTPException(503, "Could not allocate a room code")


def get_session(room_code: str, db: Session) -> GameSession:
    session = db.scalar(select(GameSession).where(GameSession.room_code == room_code.upper()))
    if not session:
        raise HTTPException(404, "Room not found")
    return session


def serialize(session: GameSession, reveal: bool = False) -> dict:
    board = []
    for item in session.board:
        question = item.question
        board.append({
            "id": item.id,
            "category_id": item.category_id,
            "category": item.category.name_ar,
            "points": item.points,
            "is_answered": item.is_answered,
            "trap": item.trap_placed_by is not None,
            "question": ({
                "id": question.id,
                "text_ar": question.text_ar,
                "type": question.type.value,
                "options": question.options,
                "correct_answer": question.correct_answer if reveal else None,
                "explanation_ar": question.explanation_ar if reveal else None,
                "source": question.source if reveal else None,
            } if (reveal or session.active_question_id == item.id) else None),
        })
    return {
        "room_code": session.room_code,
        "status": session.status.value,
        "mode": session.mode.value,
        "timer_seconds": session.timer_seconds,
        "question_started_at": session.question_started_at.isoformat() + "Z" if session.question_started_at else None,
        "active_team_id": session.active_team_id,
        "active_question_id": session.active_question_id,
        "active_double_team_id": session.active_double_team_id,
        "content_status": "verified" if all(item.question.verified for item in session.board) else "source_checked_review",
        "teams": [{"id": t.id, "name": t.name, "color": t.color, "score": t.score, "powerups_remaining": t.powerups_remaining} for t in sorted(session.teams, key=lambda team: (-team.score, team.id))],
        "board": board,
    }


@router.post("", status_code=201)
def create_session(payload: SessionCreate, db: Session = Depends(get_db)):
    questions = select_questions(db, payload.questions_per_category)
    content_status = "verified"
    if len(questions) < payload.questions_per_category * 6:
        category_counts = db.execute(
            select(Category.id, func.count(Question.id))
            .join(Question, Question.category_id == Category.id)
            .where(or_(Question.verified.is_(True), (~Question.source.startswith("PLACEHOLDER") & ~Question.source.startswith("ARCHIVED"))))
            .group_by(Category.id)
        ).all()
        smallest_pilot_category = min((count for _, count in category_counts), default=0)
        pilot_questions_per_category = min(payload.questions_per_category, smallest_pilot_category)
        if pilot_questions_per_category < 1:
            raise HTTPException(400, "لا توجد أسئلة موثقة بالمصدر كافية لبدء الغرفة بعد")
        questions = select_questions(db, pilot_questions_per_category, include_source_checked=True)
        if len(questions) < pilot_questions_per_category * 6:
            raise HTTPException(400, "لا توجد أسئلة موثقة بالمصدر كافية لبدء الغرفة بعد")
        content_status = "source_checked_review"
    if len({q.category_id for q in questions}) < 6:
        raise HTTPException(400, "A game needs six categories with verified questions")
    session = GameSession(room_code=unique_room_code(db), mode=payload.mode, timer_seconds=payload.timer_seconds)
    db.add(session)
    db.flush()
    for question in questions:
        db.add(GameQuestion(session_id=session.id, question_id=question.id, category_id=question.category_id, points=question.points))
    db.commit()
    db.refresh(session)
    return {"session": serialize(session), "timer_seconds": payload.timer_seconds, "content_status": content_status, "questions_per_category": len(questions) // 6}


@router.get("/{room_code}")
def read_session(room_code: str, db: Session = Depends(get_db)):
    return serialize(get_session(room_code, db))


@router.post("/{room_code}/teams")
def join_team(room_code: str, payload: TeamCreate, db: Session = Depends(get_db)):
    session = get_session(room_code, db)
    if session.status != SessionStatus.lobby or len(session.teams) >= 6:
        raise HTTPException(400, "The lobby is closed")
    team = Team(session_id=session.id, name=payload.name, color=payload.color)
    db.add(team)
    db.commit()
    db.refresh(team)
    return {"team": {"id": team.id, "name": team.name, "color": team.color, "score": team.score, "powerups_remaining": team.powerups_remaining}, "session": serialize(session)}


@router.post("/{room_code}/start")
def start_session(room_code: str, db: Session = Depends(get_db)):
    session = get_session(room_code, db)
    if len(session.teams) < 2:
        raise HTTPException(400, "At least two teams are required")
    session.status = SessionStatus.in_progress
    session.active_team_id = session.teams[0].id
    db.commit()
    return serialize(session)


@router.post("/{room_code}/select/{game_question_id}")
def select_question(room_code: str, game_question_id: int, team_id: int, db: Session = Depends(get_db)):
    session = get_session(room_code, db)
    item = db.get(GameQuestion, game_question_id)
    if not item or item.session_id != session.id or item.is_answered:
        raise HTTPException(400, "Question is unavailable")
    if session.mode == GameMode.turn_based and session.active_team_id != team_id:
        raise HTTPException(400, "It is not this team's turn")
    session.active_question_id = item.id
    session.active_team_id = team_id
    session.question_started_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    return serialize(session)


@router.post("/{room_code}/answer/{game_question_id}")
def answer_question(room_code: str, game_question_id: int, payload: AnswerRequest, db: Session = Depends(get_db)):
    session = get_session(room_code, db)
    item = db.get(GameQuestion, game_question_id)
    if not item or item.session_id != session.id or item.is_answered or session.active_question_id != item.id:
        raise HTTPException(400, "Question is not active")
    team = db.get(Team, payload.team_id)
    if not team or team.session_id != session.id:
        raise HTTPException(400, "Team does not belong to this room")
    double_used = session.active_double_team_id == team.id
    timed_out = session.question_started_at is not None and (datetime.now(timezone.utc).replace(tzinfo=None) - session.question_started_at).total_seconds() >= session.timer_seconds
    result = score_answer(answer="" if timed_out else payload.answer, correct_answer=item.question.correct_answer, points=item.points, double_used=double_used, trap_triggered=item.trap_placed_by is not None and item.trap_placed_by != team.id)
    team.score += result.points_delta
    item.is_answered = True
    item.answered_by_team_id = team.id
    item.was_correct = result.correct
    session.active_question_id = None
    session.active_double_team_id = None
    session.active_team_id = next((t.id for t in session.teams if t.id != team.id), team.id)
    if all(board_item.is_answered for board_item in session.board):
        session.status = SessionStatus.finished
    db.commit()
    return {"result": {"correct": result.correct, "timed_out": timed_out, "points_delta": result.points_delta, "explanation_ar": item.question.explanation_ar, "source": item.question.source}, "session": serialize(session, reveal=True)}


@router.post("/{room_code}/powerup")
def use_powerup(room_code: str, payload: PowerupRequest, db: Session = Depends(get_db)):
    session = get_session(room_code, db)
    team = db.get(Team, payload.team_id)
    if not team or team.session_id != session.id or team.powerups_remaining.get(payload.powerup, 0) < 1:
        raise HTTPException(400, "Power-up is unavailable")
    if payload.powerup == "fifty_fifty":
        if not session.active_question_id:
            raise HTTPException(400, "Select a question first")
        item = db.get(GameQuestion, session.active_question_id)
        result = {"options": remaining_options(item.question.options, item.question.correct_answer)}
    elif payload.powerup == "double_points":
        if session.active_question_id is None or session.active_team_id != team.id:
            raise HTTPException(400, "Double Points can only be armed for your active question")
        session.active_double_team_id = team.id
        result = {"armed": True}
    else:
        raise HTTPException(400, "Use the trap endpoint to place a trap")
    team.powerups_remaining = {**team.powerups_remaining, payload.powerup: 0}
    db.commit()
    return {"powerup": payload.powerup, **result, "session": serialize(session)}


@router.post("/{room_code}/trap")
def place_trap(room_code: str, payload: TrapRequest, db: Session = Depends(get_db)):
    session = get_session(room_code, db)
    team = db.get(Team, payload.team_id)
    item = db.get(GameQuestion, payload.game_question_id)
    if not team or team.session_id != session.id or not item or item.session_id != session.id or team.powerups_remaining.get("trap", 0) < 1 or item.is_answered:
        raise HTTPException(400, "Trap is unavailable")
    item.trap_placed_by = team.id
    team.powerups_remaining = {**team.powerups_remaining, "trap": 0}
    db.commit()
    return {"powerup": "trap", "session": serialize(session)}
