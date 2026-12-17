import os
from pathlib import Path
from runpy import run_path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


def test_neon_url():
    configure = run_path(str(Path(__file__).resolve().parents[2] / "deploy/start.py"))[
        "configure"
    ]
    env = {
        "RENDER_EXTERNAL_URL": "https://test.onrender.com/",
        "DATABASE_URL": "postgresql://test:example%2Fvalue@ep-test.neon.tech/db?sslmode=require&channel_binding=require",
    }
    configure(env)
    assert (
        env["DATABASE_URL"]
        == "postgresql+asyncpg://test:example%2Fvalue@ep-test.neon.tech/db?ssl=verify-full"
    )
    assert env["CORS_ORIGINS"] == "https://test.onrender.com"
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
