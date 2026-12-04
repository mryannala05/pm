import sqlite3

from pydantic import BaseModel

from app.db import new_id


class NotFoundError(Exception):
    pass


class ConflictError(Exception):
    pass


class CardOut(BaseModel):
    id: str
    title: str
    details: str
    position: int


class ColumnOut(BaseModel):
    id: str
    title: str
    position: int
    cards: list[CardOut]


class BoardOut(BaseModel):
    id: str
    columns: list[ColumnOut]


def get_board_id(conn: sqlite3.Connection, username: str) -> str:
    user_row = conn.execute(
        "SELECT id FROM users WHERE username = ?", (username,)
    ).fetchone()
    if user_row is None:
        raise NotFoundError("User not found")
    board_row = conn.execute(
        "SELECT id FROM boards WHERE user_id = ?", (user_row["id"],)
    ).fetchone()
    if board_row is None:
        raise NotFoundError("Board not found")
    return board_row["id"]


def require_column(conn: sqlite3.Connection, board_id: str, column_id: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM columns WHERE id = ? AND board_id = ?", (column_id, board_id)
    ).fetchone()
    if row is None:
        raise NotFoundError("Column not found")
    return row


def require_card(conn: sqlite3.Connection, board_id: str, card_id: str) -> sqlite3.Row:
    row = conn.execute(
        """
        SELECT cards.* FROM cards
        JOIN columns ON columns.id = cards.column_id
        WHERE cards.id = ? AND columns.board_id = ?
        """,
        (card_id, board_id),
    ).fetchone()
    if row is None:
        raise NotFoundError("Card not found")
    return row


# Must stay outside the range _resequence() produces (-(len(ordered_ids)+1)..-1),
# since it is written to a row before that row's own resequence pass runs.
_TEMP_POSITION_SENTINEL = -1_000_000_000


def _resequence(conn: sqlite3.Connection, table: str, ordered_ids: list[str]) -> None:
    for position, item_id in enumerate(ordered_ids):
        conn.execute(f"UPDATE {table} SET position = ? WHERE id = ?", (-(position + 1), item_id))
    for position, item_id in enumerate(ordered_ids):
        conn.execute(f"UPDATE {table} SET position = ? WHERE id = ?", (position, item_id))


def load_board(conn: sqlite3.Connection, board_id: str) -> BoardOut:
    columns = conn.execute(
        "SELECT * FROM columns WHERE board_id = ? ORDER BY position", (board_id,)
    ).fetchall()
    result = []
    for column in columns:
        cards = conn.execute(
            "SELECT * FROM cards WHERE column_id = ? ORDER BY position", (column["id"],)
        ).fetchall()
        result.append(
            ColumnOut(
                id=column["id"],
                title=column["title"],
                position=column["position"],
                cards=[
                    CardOut(id=c["id"], title=c["title"], details=c["details"], position=c["position"])
                    for c in cards
                ],
            )
        )
    return BoardOut(id=board_id, columns=result)


def fetch_board(conn: sqlite3.Connection, username: str) -> BoardOut:
    board_id = get_board_id(conn, username)
    return load_board(conn, board_id)


def create_column(conn: sqlite3.Connection, username: str, title: str) -> BoardOut:
    board_id = get_board_id(conn, username)
    count = conn.execute(
        "SELECT COUNT(*) AS n FROM columns WHERE board_id = ?", (board_id,)
    ).fetchone()["n"]
    conn.execute(
        "INSERT INTO columns (id, board_id, title, position) VALUES (?, ?, ?, ?)",
        (new_id(), board_id, title, count),
    )
    conn.commit()
    return load_board(conn, board_id)


def update_column(
    conn: sqlite3.Connection,
    username: str,
    column_id: str,
    title: str | None,
    position: int | None,
) -> BoardOut:
    board_id = get_board_id(conn, username)
    require_column(conn, board_id, column_id)

    if title is not None:
        conn.execute("UPDATE columns SET title = ? WHERE id = ?", (title, column_id))

    if position is not None:
        ids = [
            row["id"]
            for row in conn.execute(
                "SELECT id FROM columns WHERE board_id = ? ORDER BY position", (board_id,)
            ).fetchall()
        ]
        ids.remove(column_id)
        position = max(0, min(position, len(ids)))
        ids.insert(position, column_id)
        _resequence(conn, "columns", ids)

    conn.commit()
    return load_board(conn, board_id)


def delete_column(conn: sqlite3.Connection, username: str, column_id: str) -> BoardOut:
    board_id = get_board_id(conn, username)
    require_column(conn, board_id, column_id)

    card_count = conn.execute(
        "SELECT COUNT(*) AS n FROM cards WHERE column_id = ?", (column_id,)
    ).fetchone()["n"]
    if card_count > 0:
        raise ConflictError("Column is not empty")

    conn.execute("DELETE FROM columns WHERE id = ?", (column_id,))
    remaining = [
        row["id"]
        for row in conn.execute(
            "SELECT id FROM columns WHERE board_id = ? ORDER BY position", (board_id,)
        ).fetchall()
    ]
    _resequence(conn, "columns", remaining)
    conn.commit()
    return load_board(conn, board_id)


def create_card(
    conn: sqlite3.Connection, username: str, column_id: str, title: str, details: str
) -> BoardOut:
    board_id = get_board_id(conn, username)
    require_column(conn, board_id, column_id)
    count = conn.execute(
        "SELECT COUNT(*) AS n FROM cards WHERE column_id = ?", (column_id,)
    ).fetchone()["n"]
    conn.execute(
        "INSERT INTO cards (id, column_id, title, details, position) VALUES (?, ?, ?, ?, ?)",
        (new_id(), column_id, title, details, count),
    )
    conn.commit()
    return load_board(conn, board_id)


def _move_card_position(
    conn: sqlite3.Connection,
    card_id: str,
    source_column_id: str,
    target_column_id: str,
    position: int | None,
) -> None:
    if source_column_id == target_column_id:
        ids = [
            row["id"]
            for row in conn.execute(
                "SELECT id FROM cards WHERE column_id = ? ORDER BY position", (target_column_id,)
            ).fetchall()
        ]
        ids.remove(card_id)
        position = len(ids) if position is None else max(0, min(position, len(ids)))
        ids.insert(position, card_id)
        _resequence(conn, "cards", ids)
        return

    conn.execute(
        "UPDATE cards SET column_id = ?, position = ? WHERE id = ?",
        (target_column_id, _TEMP_POSITION_SENTINEL, card_id),
    )
    source_ids = [
        row["id"]
        for row in conn.execute(
            "SELECT id FROM cards WHERE column_id = ? ORDER BY position", (source_column_id,)
        ).fetchall()
    ]
    _resequence(conn, "cards", source_ids)

    target_ids = [
        row["id"]
        for row in conn.execute(
            "SELECT id FROM cards WHERE column_id = ? AND id != ? ORDER BY position",
            (target_column_id, card_id),
        ).fetchall()
    ]
    position = len(target_ids) if position is None else max(0, min(position, len(target_ids)))
    target_ids.insert(position, card_id)
    _resequence(conn, "cards", target_ids)


def update_card(
    conn: sqlite3.Connection,
    username: str,
    card_id: str,
    title: str | None,
    details: str | None,
    column_id: str | None,
    position: int | None,
) -> BoardOut:
    board_id = get_board_id(conn, username)
    card = require_card(conn, board_id, card_id)

    if title is not None or details is not None:
        conn.execute(
            "UPDATE cards SET title = ?, details = ? WHERE id = ?",
            (
                title if title is not None else card["title"],
                details if details is not None else card["details"],
                card_id,
            ),
        )

    if column_id is not None or position is not None:
        target_column_id = column_id if column_id is not None else card["column_id"]
        require_column(conn, board_id, target_column_id)
        _move_card_position(conn, card_id, card["column_id"], target_column_id, position)

    conn.commit()
    return load_board(conn, board_id)


def delete_card(conn: sqlite3.Connection, username: str, card_id: str) -> BoardOut:
    board_id = get_board_id(conn, username)
    card = require_card(conn, board_id, card_id)
    column_id = card["column_id"]

    conn.execute("DELETE FROM cards WHERE id = ?", (card_id,))
    remaining = [
        row["id"]
        for row in conn.execute(
            "SELECT id FROM cards WHERE column_id = ? ORDER BY position", (column_id,)
        ).fetchall()
    ]
    _resequence(conn, "cards", remaining)
    conn.commit()
    return load_board(conn, board_id)
