import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..db import SessionLocal
from ..routers.sessions import get_session, serialize

router = APIRouter()


@router.websocket("/ws/game/{room_code}")
async def game_socket(websocket: WebSocket, room_code: str):
    room_code = room_code.upper()
    await websocket.accept()
    try:
        while True:
            with SessionLocal() as db:
                try:
                    data = serialize(get_session(room_code, db))
                except Exception:
                    await websocket.close(code=4404)
                    return
            await websocket.send_json({"type": "state", "data": data})
            try:
                await asyncio.wait_for(websocket.receive_text(), timeout=1)
            except asyncio.TimeoutError:
                continue
    except WebSocketDisconnect:
        return
