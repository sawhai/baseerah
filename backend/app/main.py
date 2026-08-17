from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from .config import get_settings
from .db import Base, SessionLocal, engine
from .routers import admin, categories, questions, sessions, ws
from .services.seed import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    # Keep zero-config SQLite development databases compatible with new question fields.
    # Production deployments should run `python -m alembic upgrade head` instead.
    with engine.begin() as connection:
        question_columns = {column["name"] for column in inspect(connection).get_columns("questions")}
        if "age_group" not in question_columns:
            connection.execute(text("ALTER TABLE questions ADD COLUMN age_group VARCHAR(20) NOT NULL DEFAULT '11-14'"))
    seed_path = Path(__file__).resolve().parents[2] / "seed_data" / "questions_seed.json"
    if seed_path.exists():
        with SessionLocal() as db:
            seed_database(db, seed_path)
    yield


app = FastAPI(title="Baseerah | بصيرة", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origin_list, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(categories.router)
app.include_router(questions.router)
app.include_router(sessions.router)
app.include_router(admin.router)
app.include_router(ws.router)


@app.get("/health")
def health():
    return {"status": "ok"}
