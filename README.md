# Baseerah (بصيرة)

Baseerah is an Arabic-first, family-friendly group trivia game inspired by the structure of Seen Jeem. It is a platform for verified, reviewer-approved educational content about Twelver Shia Islam; the repository intentionally contains placeholder questions only.

## Quick start with Docker

```bash
docker compose up --build
```

- Frontend: http://localhost:5173
- API docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

For a backend-only local run, SQLite is used by default:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## How to play

1. Open the frontend and create a room. Seed data loads automatically when the database has no categories.
2. Share the room code, add 2–6 teams, and start the game.
3. Select an unused category and point value. Questions, scoring, and explanations are synchronized over WebSockets.
4. Use Fifty-Fifty, Double Points, or Trap from the active question panel.

Questions must include `verified: true` and a real citation before they can enter a live game. The included examples are deliberately marked `verified: false` and must not be presented as religious content.

`seed_data/questions_batch_01.json`, `questions_batch_02.json`, and `questions_batch_03_board_fill.json` provide 38 source-checked Arabic multiple-choice questions. Every category can fill the complete 100–600 board; the picker selects one question per score level for a 36-cell game. They remain unverified until a qualified reviewer approves each cited question and answer.


Admin endpoints are lightweight and development-oriented: `GET/POST /api/categories`, `GET/POST /api/questions`, `PUT/DELETE /api/questions/{id}`, `POST /api/questions/import`, and `GET /api/admin/analytics`. Set `ADMIN_TOKEN` and send `X-Admin-Token` for write/import/analytics operations.

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./baseerah.db` | SQLAlchemy database URL |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated frontend origins |
| `ADMIN_TOKEN` | empty | Optional admin token |
| `QUESTION_TIMER_SECONDS` | `30` | Default question timer |

## Tests

```bash
cd backend
pytest
```

React + Vite is used to keep the API reusable for future mobile controllers. Turn-based mode is the default for a shared-screen v1, while buzzer mode is part of the persisted API model.
