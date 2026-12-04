import json

import pytest
from fastapi.testclient import TestClient

from app import chat as chat_module
from app.db import get_db_path
from app.main import app, sessions
from app.openrouter import OpenRouterError


@pytest.fixture()
def client(tmp_path):
    db_path = tmp_path / "test.sqlite3"
    app.dependency_overrides[get_db_path] = lambda: str(db_path)
    sessions.clear()
    with TestClient(app) as test_client:
        test_client.post("/api/auth/login", json={"username": "user", "password": "password"})
        yield test_client
    app.dependency_overrides.pop(get_db_path, None)


def _mock_ai(monkeypatch, raw_response: str | None = None, raise_error: Exception | None = None) -> None:
    async def fake_complete(messages, *, response_format=None):
        if raise_error is not None:
            raise raise_error
        return raw_response

    monkeypatch.setattr(chat_module, "complete", fake_complete)


def test_requires_authentication(client: TestClient) -> None:
    client.post("/api/auth/logout")
    assert client.get("/api/chat").status_code == 401


def test_history_starts_empty(client: TestClient) -> None:
    assert client.get("/api/chat").json() == []


def test_send_message_without_changes_persists_history(client: TestClient, monkeypatch) -> None:
    _mock_ai(monkeypatch, raw_response=json.dumps({"reply": "Sure thing!", "changes": []}))

    response = client.post("/api/chat", json={"content": "What's on the board?"})
    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "Sure thing!"
    assert [m["role"] for m in body["messages"]] == ["user", "assistant"]

    history = client.get("/api/chat").json()
    assert [m["content"] for m in history] == ["What's on the board?", "Sure thing!"]
    assert [m["position"] for m in history] == [0, 1]


def test_send_message_with_valid_card_change_applies_it(client: TestClient, monkeypatch) -> None:
    board = client.get("/api/board").json()
    column_id = board["columns"][0]["id"]

    _mock_ai(
        monkeypatch,
        raw_response=json.dumps(
            {
                "reply": "Added it.",
                "changes": [
                    {
                        "action": "create_card",
                        "column_id": column_id,
                        "card_id": None,
                        "title": "AI-created task",
                        "details": "From chat",
                        "position": None,
                    }
                ],
            }
        ),
    )

    response = client.post("/api/chat", json={"content": "Add a card"})
    assert response.status_code == 200
    body = response.json()
    titles = [c["title"] for c in body["board"]["columns"][0]["cards"]]
    assert "AI-created task" in titles

    board_after = client.get("/api/board").json()
    assert "AI-created task" in [c["title"] for c in board_after["columns"][0]["cards"]]


def test_send_message_with_move_change_relocates_card(client: TestClient, monkeypatch) -> None:
    board = client.get("/api/board").json()
    card_id = board["columns"][0]["cards"][0]["id"]
    target_column_id = board["columns"][1]["id"]

    _mock_ai(
        monkeypatch,
        raw_response=json.dumps(
            {
                "reply": "Moved it.",
                "changes": [
                    {
                        "action": "move_card",
                        "column_id": target_column_id,
                        "card_id": card_id,
                        "title": None,
                        "details": None,
                        "position": 0,
                    }
                ],
            }
        ),
    )

    response = client.post("/api/chat", json={"content": "Move it"})
    assert response.status_code == 200
    body = response.json()
    target_card_ids = [c["id"] for c in body["board"]["columns"][1]["cards"]]
    assert card_id in target_card_ids


def test_send_message_rejects_invalid_card_reference_without_side_effects(
    client: TestClient, monkeypatch
) -> None:
    _mock_ai(
        monkeypatch,
        raw_response=json.dumps(
            {
                "reply": "Done.",
                "changes": [
                    {
                        "action": "delete_card",
                        "column_id": None,
                        "card_id": "does-not-exist",
                        "title": None,
                        "details": None,
                        "position": None,
                    }
                ],
            }
        ),
    )

    response = client.post("/api/chat", json={"content": "Delete it"})
    assert response.status_code == 502
    assert client.get("/api/chat").json() == []


def test_send_message_rejects_malformed_json(client: TestClient, monkeypatch) -> None:
    _mock_ai(monkeypatch, raw_response="not json")

    response = client.post("/api/chat", json={"content": "hi"})
    assert response.status_code == 502
    assert client.get("/api/chat").json() == []


def test_send_message_surfaces_provider_errors(client: TestClient, monkeypatch) -> None:
    _mock_ai(monkeypatch, raise_error=OpenRouterError("boom"))

    response = client.post("/api/chat", json={"content": "hi"})
    assert response.status_code == 502
    assert client.get("/api/chat").json() == []
