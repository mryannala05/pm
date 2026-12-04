from fastapi.testclient import TestClient

from app.main import app, sessions


def test_login_sets_http_only_session_and_restores_it() -> None:
    sessions.clear()
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/login",
            json={"username": "user", "password": "password"},
        )

        assert response.status_code == 200
        assert response.json() == {"authenticated": True, "username": "user"}
        cookie = response.headers["set-cookie"].lower()
        assert "httponly" in cookie
        assert "samesite=lax" in cookie
        assert "secure" not in cookie
        assert client.get("/api/auth/me").json() == {
            "authenticated": True,
            "username": "user",
        }


def test_invalid_credentials_do_not_create_a_session() -> None:
    sessions.clear()
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/login",
            json={"username": "user", "password": "incorrect"},
        )

        assert response.status_code == 401
        assert client.get("/api/auth/me").json() == {
            "authenticated": False,
            "username": None,
        }


def test_logout_invalidates_and_clears_the_session() -> None:
    sessions.clear()
    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "user", "password": "password"})

        response = client.post("/api/auth/logout")

        assert response.status_code == 200
        assert response.json() == {"authenticated": False}
        assert client.get("/api/auth/me").json() == {
            "authenticated": False,
            "username": None,
        }
