import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from fastapi import Depends

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS boards (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS columns (
    id TEXT PRIMARY KEY,
    board_id TEXT NOT NULL REFERENCES boards(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    position INTEGER NOT NULL,
    UNIQUE (board_id, position)
);

CREATE TABLE IF NOT EXISTS cards (
    id TEXT PRIMARY KEY,
    column_id TEXT NOT NULL REFERENCES columns(id) ON DELETE RESTRICT,
    title TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '',
    position INTEGER NOT NULL,
    UNIQUE (column_id, position)
);

CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    board_id TEXT NOT NULL UNIQUE REFERENCES boards(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    position INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (conversation_id, position)
);
"""

MVP_USERNAME = "user"

DEMO_BOARD: list[tuple[str, list[tuple[str, str]]]] = [
    (
        "Backlog",
        [
            ("Align roadmap themes", "Draft quarterly themes with impact statements and metrics."),
            ("Gather customer signals", "Review support tags, sales notes, and churn feedback."),
        ],
    ),
    (
        "Discovery",
        [
            ("Prototype analytics view", "Sketch initial dashboard layout and key drill-downs."),
        ],
    ),
    (
        "In Progress",
        [
            ("Refine status language", "Standardize column labels and tone across the board."),
            ("Design card layout", "Add hierarchy and spacing for scanning dense lists."),
        ],
    ),
    (
        "Review",
        [
            ("QA micro-interactions", "Verify hover, focus, and loading states."),
        ],
    ),
    (
        "Done",
        [
            ("Ship marketing page", "Final copy approved and asset pack delivered."),
            ("Close onboarding sprint", "Document release notes and share internally."),
        ],
    ),
]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id() -> str:
    return uuid.uuid4().hex


def get_db_path() -> str:
    return os.getenv("DATABASE_PATH", "data/kanban.sqlite3")


def connect(db_path: str) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_SQL)
    _seed_mvp_user(conn)
    conn.commit()
    return conn


def _seed_mvp_user(conn: sqlite3.Connection) -> None:
    user_row = conn.execute(
        "SELECT id FROM users WHERE username = ?", (MVP_USERNAME,)
    ).fetchone()
    if user_row is None:
        user_id = new_id()
        conn.execute(
            "INSERT INTO users (id, username, created_at) VALUES (?, ?, ?)",
            (user_id, MVP_USERNAME, now_iso()),
        )
    else:
        user_id = user_row["id"]

    if conn.execute("SELECT id FROM boards WHERE user_id = ?", (user_id,)).fetchone():
        return

    board_id = new_id()
    now = now_iso()
    conn.execute(
        "INSERT INTO boards (id, user_id, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (board_id, user_id, now, now),
    )
    for column_position, (title, cards) in enumerate(DEMO_BOARD):
        column_id = new_id()
        conn.execute(
            "INSERT INTO columns (id, board_id, title, position) VALUES (?, ?, ?, ?)",
            (column_id, board_id, title, column_position),
        )
        for card_position, (card_title, details) in enumerate(cards):
            conn.execute(
                "INSERT INTO cards (id, column_id, title, details, position) VALUES (?, ?, ?, ?, ?)",
                (new_id(), column_id, card_title, details, card_position),
            )

    conn.execute(
        "INSERT INTO conversations (id, board_id, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (new_id(), board_id, now, now),
    )


def get_connection(db_path: str = Depends(get_db_path)) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
    finally:
        conn.close()
