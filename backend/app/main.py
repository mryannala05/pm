import os
import secrets
import sqlite3
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.board import (
    BoardOut,
    ConflictError,
    NotFoundError,
    create_card,
    create_column,
    delete_card,
    delete_column,
    fetch_board,
    update_card,
    update_column,
)
from app.chat import AIResponseError, ChatResult, MessageOut, fetch_history, send_message
from app.db import get_connection

app = FastAPI(title="Kanban Studio API")
sessions: dict[str, str] = {}
COOKIE_NAME = "kanban_session"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"


class LoginRequest(BaseModel):
    username: str
    password: str


def current_user(request: Request) -> str:
    session_id = request.cookies.get(COOKIE_NAME)
    user_id = sessions.get(session_id or "")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return user_id


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/auth/login")
def login(payload: LoginRequest, response: Response) -> dict[str, str | bool]:
    if payload.username != "user" or payload.password != "password":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    session_id = secrets.token_urlsafe(32)
    sessions[session_id] = "user"
    response.set_cookie(
        COOKIE_NAME,
        session_id,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )
    return {"authenticated": True, "username": "user"}


@app.get("/api/auth/me")
def session(request: Request) -> dict[str, str | bool | None]:
    session_id = request.cookies.get(COOKIE_NAME)
    user_id = sessions.get(session_id or "")
    return {"authenticated": user_id is not None, "username": user_id}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response) -> dict[str, bool]:
    session_id = request.cookies.get(COOKIE_NAME)
    if session_id:
        sessions.pop(session_id, None)
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, secure=COOKIE_SECURE, samesite="lax")
    return {"authenticated": False}


class CreateColumnRequest(BaseModel):
    title: str


class UpdateColumnRequest(BaseModel):
    title: str | None = None
    position: int | None = None


class CreateCardRequest(BaseModel):
    title: str
    details: str = ""


class UpdateCardRequest(BaseModel):
    title: str | None = None
    details: str | None = None
    column_id: str | None = None
    position: int | None = None


def _run(fn, *args) -> BoardOut:
    try:
        return fn(*args)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@app.get("/api/board")
def get_board(
    user: str = Depends(current_user), conn: sqlite3.Connection = Depends(get_connection)
) -> BoardOut:
    return _run(fetch_board, conn, user)


@app.post("/api/board/columns", status_code=status.HTTP_201_CREATED)
def add_column(
    payload: CreateColumnRequest,
    user: str = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_connection),
) -> BoardOut:
    return _run(create_column, conn, user, payload.title)


@app.patch("/api/board/columns/{column_id}")
def patch_column(
    column_id: str,
    payload: UpdateColumnRequest,
    user: str = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_connection),
) -> BoardOut:
    return _run(update_column, conn, user, column_id, payload.title, payload.position)


@app.delete("/api/board/columns/{column_id}")
def remove_column(
    column_id: str,
    user: str = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_connection),
) -> BoardOut:
    return _run(delete_column, conn, user, column_id)


@app.post("/api/board/columns/{column_id}/cards", status_code=status.HTTP_201_CREATED)
def add_card(
    column_id: str,
    payload: CreateCardRequest,
    user: str = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_connection),
) -> BoardOut:
    return _run(create_card, conn, user, column_id, payload.title, payload.details)


@app.patch("/api/board/cards/{card_id}")
def patch_card(
    card_id: str,
    payload: UpdateCardRequest,
    user: str = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_connection),
) -> BoardOut:
    return _run(
        update_card,
        conn,
        user,
        card_id,
        payload.title,
        payload.details,
        payload.column_id,
        payload.position,
    )


@app.delete("/api/board/cards/{card_id}")
def remove_card(
    card_id: str,
    user: str = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_connection),
) -> BoardOut:
    return _run(delete_card, conn, user, card_id)


class SendMessageRequest(BaseModel):
    content: str


@app.get("/api/chat")
def get_chat_history(
    user: str = Depends(current_user), conn: sqlite3.Connection = Depends(get_connection)
) -> list[MessageOut]:
    try:
        return fetch_history(conn, user)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.post("/api/chat")
async def post_chat_message(
    payload: SendMessageRequest,
    user: str = Depends(current_user),
    conn: sqlite3.Connection = Depends(get_connection),
) -> ChatResult:
    try:
        return await send_message(conn, user, payload.content)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AIResponseError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


static_dir = Path(os.getenv("STATIC_DIR", Path(__file__).resolve().parent / "static"))
if static_dir.is_dir():
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="frontend")
