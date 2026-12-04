import pytest
from fastapi.testclient import TestClient

from app.db import get_db_path
from app.main import app, sessions


@pytest.fixture()
def client(tmp_path):
    db_path = tmp_path / "test.sqlite3"
    app.dependency_overrides[get_db_path] = lambda: str(db_path)
    sessions.clear()
    with TestClient(app) as test_client:
        test_client.post("/api/auth/login", json={"username": "user", "password": "password"})
        yield test_client
    app.dependency_overrides.pop(get_db_path, None)


def test_requires_authentication(client: TestClient) -> None:
    client.post("/api/auth/logout")
    response = client.get("/api/board")
    assert response.status_code == 401


def test_fetch_board_returns_seeded_demo_content(client: TestClient) -> None:
    board = client.get("/api/board").json()
    assert [column["title"] for column in board["columns"]] == [
        "Backlog",
        "Discovery",
        "In Progress",
        "Review",
        "Done",
    ]
    assert [card["title"] for card in board["columns"][0]["cards"]] == [
        "Align roadmap themes",
        "Gather customer signals",
    ]


def test_board_persists_across_requests(client: TestClient) -> None:
    client.post("/api/board/columns", json={"title": "Blocked"})
    board = client.get("/api/board").json()
    assert board["columns"][-1]["title"] == "Blocked"


def test_create_rename_and_reorder_column(client: TestClient) -> None:
    board = client.post("/api/board/columns", json={"title": "Blocked"}).json()
    column_id = board["columns"][-1]["id"]
    assert board["columns"][-1]["position"] == 5

    board = client.patch(f"/api/board/columns/{column_id}", json={"title": "On Hold"}).json()
    assert board["columns"][-1]["title"] == "On Hold"

    board = client.patch(f"/api/board/columns/{column_id}", json={"position": 0}).json()
    assert board["columns"][0]["id"] == column_id
    assert [column["position"] for column in board["columns"]] == [0, 1, 2, 3, 4, 5]


def test_delete_empty_column_succeeds(client: TestClient) -> None:
    board = client.post("/api/board/columns", json={"title": "Blocked"}).json()
    column_id = board["columns"][-1]["id"]

    board = client.delete(f"/api/board/columns/{column_id}").json()
    assert all(column["id"] != column_id for column in board["columns"])
    assert [column["position"] for column in board["columns"]] == [0, 1, 2, 3, 4]


def test_delete_non_empty_column_is_rejected(client: TestClient) -> None:
    board = client.get("/api/board").json()
    non_empty_column_id = board["columns"][0]["id"]

    response = client.delete(f"/api/board/columns/{non_empty_column_id}")
    assert response.status_code == 409


def test_create_update_and_delete_card(client: TestClient) -> None:
    board = client.get("/api/board").json()
    column_id = board["columns"][1]["id"]

    board = client.post(
        f"/api/board/columns/{column_id}/cards",
        json={"title": "New task", "details": "Some details"},
    ).json()
    card = board["columns"][1]["cards"][-1]
    assert card["title"] == "New task"
    assert card["position"] == 1

    board = client.patch(f"/api/board/cards/{card['id']}", json={"title": "Updated task"}).json()
    updated = board["columns"][1]["cards"][-1]
    assert updated["title"] == "Updated task"
    assert updated["details"] == "Some details"

    board = client.delete(f"/api/board/cards/{card['id']}").json()
    remaining_titles = [c["title"] for c in board["columns"][1]["cards"]]
    assert remaining_titles == ["Prototype analytics view"]


def test_move_card_within_same_column_reorders(client: TestClient) -> None:
    board = client.get("/api/board").json()
    column = board["columns"][0]
    first_card_id = column["cards"][0]["id"]
    second_card_id = column["cards"][1]["id"]

    board = client.patch(f"/api/board/cards/{second_card_id}", json={"position": 0}).json()
    reordered = board["columns"][0]["cards"]
    assert [card["id"] for card in reordered] == [second_card_id, first_card_id]
    assert [card["position"] for card in reordered] == [0, 1]


def test_move_card_to_another_column_resequences_both(client: TestClient) -> None:
    board = client.get("/api/board").json()
    source_column = board["columns"][0]
    target_column = board["columns"][1]
    moved_card_id = source_column["cards"][0]["id"]

    board = client.patch(
        f"/api/board/cards/{moved_card_id}", json={"column_id": target_column["id"], "position": 0}
    ).json()

    new_source = next(c for c in board["columns"] if c["id"] == source_column["id"])
    new_target = next(c for c in board["columns"] if c["id"] == target_column["id"])
    assert [card["id"] for card in new_source["cards"]] == [source_column["cards"][1]["id"]]
    assert new_source["cards"][0]["position"] == 0
    assert [card["id"] for card in new_target["cards"]][0] == moved_card_id
    assert [card["position"] for card in new_target["cards"]] == list(range(len(new_target["cards"])))


def test_move_card_to_the_end_of_a_non_empty_target_column(client: TestClient) -> None:
    board = client.get("/api/board").json()
    source_column = board["columns"][0]
    target_column = board["columns"][1]
    assert len(target_column["cards"]) == 1
    moved_card_id = source_column["cards"][0]["id"]

    response = client.patch(
        f"/api/board/cards/{moved_card_id}", json={"column_id": target_column["id"], "position": 1}
    )
    assert response.status_code == 200
    board = response.json()

    new_target = next(c for c in board["columns"] if c["id"] == target_column["id"])
    assert [card["id"] for card in new_target["cards"]][-1] == moved_card_id
    assert [card["position"] for card in new_target["cards"]] == list(range(len(new_target["cards"])))


def test_invalid_column_and_card_ids_return_404(client: TestClient) -> None:
    assert client.patch("/api/board/columns/missing", json={"title": "x"}).status_code == 404
    assert client.delete("/api/board/columns/missing").status_code == 404
    assert client.patch("/api/board/cards/missing", json={"title": "x"}).status_code == 404
    assert client.delete("/api/board/cards/missing").status_code == 404
    assert (
        client.post("/api/board/columns/missing/cards", json={"title": "x"}).status_code == 404
    )
