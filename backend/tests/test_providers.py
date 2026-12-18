"""No external credentials or network traffic in these protocol tests."""

import json
import secrets

import httpx
import pytest

from app.core.config import settings as cfg
from app.rag.generator import search_text
from app.services import providers


@pytest.mark.parametrize(
    "name,path,wire",
    [
        (
            "openai",
            "/v1/chat/completions",
            'data: {"choices":[{"delta":{"content":"Hello [1]"}}]}\n\ndata: [DONE]\n',
        ),
        (
            "gemini",
            ":streamGenerateContent",
            'data: {"candidates":[{"content":{"parts":[{"text":"Hello [1]"}]}}]}\n\n',
        ),
        ("ollama", "/api/chat", '{"message":{"content":"Hello [1]"},"done":true}\n'),
    ],
)
async def test_http_protocol(monkeypatch, name, path, wire):
    monkeypatch.setattr(cfg, "google_api_key", secrets.token_urlsafe(16))
    monkeypatch.setattr(cfg, "gemini_live_chat", True)
    monkeypatch.setattr(cfg, "openai_api_key", secrets.token_urlsafe(16))
    monkeypatch.setattr(cfg, "ollama_base_url", "http://localhost:11434")

    def handler(request):
        assert request.url.path.endswith(path)
        body = json.loads(request.content)
        if name == "gemini":
            assert request.headers["x-goog-api-key"] == cfg.google_api_key
            assert body["systemInstruction"]["parts"][0]["text"] == "trusted"
        else:
            assert body["stream"] and body["messages"][0] == dict(
                role="system", content="trusted"
            )
        return httpx.Response(200, text=wire)

    factory = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: factory(transport=httpx.MockTransport(handler), **kw),
    )
    assert [x async for x in providers.stream(name, "trusted", "user")] == ["Hello [1]"]


async def test_context_and_translation(monkeypatch):
    async def fake(provider, system, content):
        assert "Translate" in system
        yield "sleep duration"

    monkeypatch.setattr(providers, "stream", fake)
    for q in ("नींद", "ઊંઘ"):
        assert await search_text("gemini", q, []) == "sleep duration"
    assert "sleep" in await search_text(
        "gemini", "Why?", [{"role": "user", "content": "sleep"}]
    )
