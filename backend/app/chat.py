import json
import sqlite3
from typing import Any

from pydantic import BaseModel

from app.board import (
    BoardOut,
    NotFoundError,
    create_card,
    delete_card,
    get_board_id,
    load_board,
    require_card,
    require_column,
    update_card,
)
from app.db import new_id, now_iso
from app.openrouter import OpenRouterError, complete

ALLOWED_ACTIONS = {"create_card", "update_card", "move_card", "delete_card"}


class AIResponseError(Exception):
    pass


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    position: int
    created_at: str


class ChatResult(BaseModel):
    reply: str
    board: BoardOut
    messages: list[MessageOut]


RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "json_schema",
    "json_schema": {
        "name": "board_chat_reply",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "reply": {"type": "string"},
                "changes": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "action": {
                                "type": "string",
                                "enum": sorted(ALLOWED_ACTIONS),
                            },
                            "column_id": {"type": ["string", "null"]},
                            "card_id": {"type": ["string", "null"]},
                            "title": {"type": ["string", "null"]},
                            "details": {"type": ["string", "null"]},
                            "position": {"type": ["integer", "null"]},
                        },
                        "required": ["action", "column_id", "card_id", "title", "details", "position"],
                        "additionalProperties": False,
                    },
                },
            },
            "required": ["reply", "changes"],
            "additionalProperties": False,
        },
    },
}


def _get_conversation_id(conn: sqlite3.Connection, board_id: str) -> str:
    row = conn.execute(
        "SELECT id FROM conversations WHERE board_id = ?", (board_id,)
    ).fetchone()
    if row is None:
        raise AIResponseError("Conversation not found")
    return row["id"]


def _list_messages(conn: sqlite3.Connection, conversation_id: str) -> list[MessageOut]:
    rows = conn.execute(
        "SELECT * FROM messages WHERE conversation_id = ? ORDER BY position", (conversation_id,)
    ).fetchall()
    return [
        MessageOut(
            id=row["id"],
            role=row["role"],
            content=row["content"],
            position=row["position"],
            created_at=row["created_at"],
        )
        for row in rows
    ]


def _append_message(
    conn: sqlite3.Connection, conversation_id: str, role: str, content: str
) -> MessageOut:
    position = conn.execute(
        "SELECT COUNT(*) AS n FROM messages WHERE conversation_id = ?", (conversation_id,)
    ).fetchone()["n"]
    message_id = new_id()
    created_at = now_iso()
    conn.execute(
        "INSERT INTO messages (id, conversation_id, role, content, position, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (message_id, conversation_id, role, content, position, created_at),
    )
    return MessageOut(id=message_id, role=role, content=content, position=position, created_at=created_at)


def fetch_history(conn: sqlite3.Connection, username: str) -> list[MessageOut]:
    board_id = get_board_id(conn, username)
    conversation_id = _get_conversation_id(conn, board_id)
    return _list_messages(conn, conversation_id)


def _validate_changes(conn: sqlite3.Connection, board_id: str, changes: list[dict]) -> None:
    try:
        for change in changes:
            if not isinstance(change, dict):
                raise AIResponseError("Each change must be an object")
            action = change.get("action")
            if action not in ALLOWED_ACTIONS:
                raise AIResponseError(f"Unknown change action: {action!r}")

            if action == "create_card":
                if not change.get("column_id") or not change.get("title"):
                    raise AIResponseError("create_card requires column_id and title")
                require_column(conn, board_id, change["column_id"])
            elif action == "update_card":
                if not change.get("card_id"):
                    raise AIResponseError("update_card requires card_id")
                require_card(conn, board_id, change["card_id"])
            elif action == "move_card":
                if not change.get("card_id") or not change.get("column_id"):
                    raise AIResponseError("move_card requires card_id and column_id")
                require_card(conn, board_id, change["card_id"])
                require_column(conn, board_id, change["column_id"])
            elif action == "delete_card":
                if not change.get("card_id"):
                    raise AIResponseError("delete_card requires card_id")
                require_card(conn, board_id, change["card_id"])
    except NotFoundError as exc:
        raise AIResponseError(f"The assistant referenced a change that does not exist: {exc}") from exc


def _apply_changes(conn: sqlite3.Connection, username: str, changes: list[dict]) -> None:
    for change in changes:
        action = change["action"]
        if action == "create_card":
            create_card(conn, username, change["column_id"], change["title"], change.get("details") or "")
        elif action == "update_card":
            update_card(conn, username, change["card_id"], change.get("title"), change.get("details"), None, None)
        elif action == "move_card":
            update_card(
                conn, username, change["card_id"], None, None, change["column_id"], change.get("position")
            )
        elif action == "delete_card":
            delete_card(conn, username, change["card_id"])


def _system_prompt(board: BoardOut) -> str:
    return (
        "You manage a Kanban board for the user. Respond only with JSON matching the "
        "required schema. You may create, edit, or move one or more cards via the "
        "`changes` array; leave it empty for a plain reply with no board changes. "
        "Every column_id and card_id you use in a change must already exist in the "
        "board state below.\n\n"
        f"Current board state (JSON): {json.dumps(board.model_dump())}"
    )


async def send_message(conn: sqlite3.Connection, username: str, content: str) -> ChatResult:
    board_id = get_board_id(conn, username)
    conversation_id = _get_conversation_id(conn, board_id)
    board = load_board(conn, board_id)
    history = _list_messages(conn, conversation_id)

    prompt_messages = [{"role": "system", "content": _system_prompt(board)}]
    prompt_messages.extend({"role": message.role, "content": message.content} for message in history)
    prompt_messages.append({"role": "user", "content": content})

    try:
        raw = await complete(prompt_messages, response_format=RESPONSE_SCHEMA)
    except OpenRouterError as exc:
        raise AIResponseError(str(exc)) from exc

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AIResponseError("The assistant returned invalid JSON") from exc

    if not isinstance(parsed, dict):
        raise AIResponseError("The assistant response was not a JSON object")

    reply = parsed.get("reply")
    changes = parsed.get("changes") or []
    if not isinstance(reply, str) or not isinstance(changes, list):
        raise AIResponseError("The assistant response had an unexpected shape")

    _validate_changes(conn, board_id, changes)
    _apply_changes(conn, username, changes)

    user_message = _append_message(conn, conversation_id, "user", content)
    assistant_message = _append_message(conn, conversation_id, "assistant", reply)
    conn.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now_iso(), conversation_id))
    conn.commit()

    board_after = load_board(conn, board_id)
    return ChatResult(reply=reply, board=board_after, messages=[user_message, assistant_message])
