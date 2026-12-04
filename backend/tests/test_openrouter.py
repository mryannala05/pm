import asyncio
import json

import httpx2 as httpx
import pytest

from app import openrouter

_RealAsyncClient = httpx.AsyncClient


def _client_factory(handler):
    def factory(**kwargs):
        kwargs.pop("timeout", None)
        return _RealAsyncClient(transport=httpx.MockTransport(handler), **kwargs)

    return factory


def test_complete_sends_model_and_auth_header_and_parses_reply(monkeypatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["headers"] = dict(request.headers)
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": "4"}}]})

    monkeypatch.setattr(openrouter.httpx, "AsyncClient", _client_factory(handler))

    result = asyncio.run(openrouter.complete([{"role": "user", "content": "2+2"}]))

    assert result == "4"
    assert captured["payload"]["model"] == "openai/gpt-oss-120b"
    assert captured["payload"]["messages"] == [{"role": "user", "content": "2+2"}]
    assert captured["headers"]["authorization"] == "Bearer test-key"


def test_complete_includes_response_format_when_given(monkeypatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]})

    monkeypatch.setattr(openrouter.httpx, "AsyncClient", _client_factory(handler))

    schema = {"type": "json_schema", "json_schema": {"name": "x"}}
    asyncio.run(
        openrouter.complete([{"role": "user", "content": "hi"}], response_format=schema)
    )

    assert captured["payload"]["response_format"] == schema


def test_complete_raises_when_api_key_missing(monkeypatch) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    with pytest.raises(openrouter.OpenRouterError):
        asyncio.run(openrouter.complete([{"role": "user", "content": "hi"}]))


def test_complete_raises_on_provider_http_error(monkeypatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "boom"})

    monkeypatch.setattr(openrouter.httpx, "AsyncClient", _client_factory(handler))

    with pytest.raises(openrouter.OpenRouterError):
        asyncio.run(openrouter.complete([{"role": "user", "content": "hi"}]))


def test_complete_raises_on_malformed_response(monkeypatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"unexpected": "shape"})

    monkeypatch.setattr(openrouter.httpx, "AsyncClient", _client_factory(handler))

    with pytest.raises(openrouter.OpenRouterError):
        asyncio.run(openrouter.complete([{"role": "user", "content": "hi"}]))
