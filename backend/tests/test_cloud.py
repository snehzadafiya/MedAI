import os
from pathlib import Path
from runpy import run_path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.middleware.limits import Limits


async def test_static_assets_do_not_consume_api_budget(monkeypatch):
    from fastapi import FastAPI

    from app.core.config import settings

    monkeypatch.setattr(settings, "rate_limit", 2)
    service = FastAPI()
    service.add_middleware(Limits)

    @service.get("/assets/app.js")
    @service.get("/api/v1/providers")
    async def respond():
        return {}

    async with AsyncClient(
        transport=ASGITransport(app=service), base_url="https://test"
    ) as client:
        for _ in range(4):
            assert (await client.get("/assets/app.js")).status_code == 200
        for expected in (200, 200, 429):
            assert (await client.get("/api/v1/providers")).status_code == expected
        assert (await client.get("/assets/app.js")).status_code == 200


def test_neon_url():
    configure = run_path(str(Path(__file__).resolve().parents[2] / "deploy/start.py"))[
        "configure"
    ]
    env = {
        "RENDER_EXTERNAL_URL": "https://test.onrender.com/",
        "GOOGLE_API_KEY": "blocked",
        "DATABASE_URL": "postgresql://test:example%2Fvalue@ep-test.neon.tech/db?sslmode=require&channel_binding=require",
    }
    configure(env)
    assert not env["GOOGLE_API_KEY"]
    assert (
        env["DATABASE_URL"]
        == "postgresql+asyncpg://test:example%2Fvalue@ep-test.neon.tech/db?ssl=verify-full"
    )
    assert env["CORS_ORIGINS"] == "https://test.onrender.com"
    production = {
        "RENDER_EXTERNAL_URL": "https://medai-snd2.onrender.com",
        "DATABASE_URL": "postgresql://example:example@ep-test.neon.tech/db",
    }
    configure(production)
    assert production["CORS_ORIGINS"].split(",") == [
        "https://medai-snd2.onrender.com",
        "https://medai-snehzadafiya.netlify.app",
    ]
    env["DATABASE_URL"] = env["DATABASE_URL"].replace("ep-test.", "ep-test-pooler.")
    with pytest.raises(ValueError):
        configure(env)


@pytest.mark.skipif(
    not os.getenv("STATIC_DIR"), reason="Requires a production UI bundle"
)
async def test_cloud_routes():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="https://test"
    ) as client:
        for route in ("/", "/chat", "/settings", "/admin/documents", "/register"):
            page = await client.get(route)
            assert page.status_code == 200 and 'id="root"' in page.text
            assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
        assert (await client.get("/mark.svg")).status_code == 200
        assert (await client.get("/.env")).status_code == 404
        assert (await client.get("/api/v1/missing")).status_code == 404
        assert (await client.get("/api/v1/health")).json()["status"] == "ok"


async def test_legacy_pages_leave_api_on_render():
    from app.main import LegacyPages

    async with AsyncClient(
        transport=ASGITransport(app=LegacyPages(app)),
        base_url="https://medai-snd2.onrender.com",
    ) as client:
        for path in [
            "/",
            "/index.html",
            "/settings",
            "/chat",
            "/chat/abc",
            "/admin/users",
            "/register",
            "/login/",
        ]:
            for method in ["GET", "HEAD"]:
                page = await client.request(method, path + "?next=https://example.org")
                assert page.status_code == 308
                assert page.headers[
                    "location"
                ] == "https://medai-snehzadafiya.netlify.app" + (
                    "/" if path == "/index.html" else path.rstrip("/") or "/"
                )
        assert (await client.get("/api/v1/health")).status_code == 200
        assert (await client.get("/openapi.json")).status_code == 200
        assert (await client.get("/api/v1/missing")).status_code == 404
        assert (
            await client.post("/api/v1/chat/stream", json={"question": "test"})
        ).status_code == 401
