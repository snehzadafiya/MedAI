"""Run migrations and seed before starting a single same-origin API and UI."""

import os
import subprocess
import sys
from urllib.parse import urlsplit, urlunsplit


def configure(env):
    # Live study uses its own encrypted envelope. Raw cloud chat stays off.
    env["GOOGLE_API_KEY"] = ""
    env["OPENAI_API_KEY"] = ""
    env["OLLAMA_BASE_URL"] = ""
    url = urlsplit(env["DATABASE_URL"])
    if (
        url.scheme not in ("postgres", "postgresql", "postgresql+asyncpg")
        or not url.hostname
        or not url.password
    ):
        raise ValueError("Provide a direct Postgres connection string")
    if "-pooler." in url.hostname:
        raise ValueError("Turn off Neon connection pooling before copying the URL")
    # The Neon console includes libpq-specific parameters. asyncpg needs ssl.
    env["DATABASE_URL"] = urlunsplit(
        ("postgresql+asyncpg", url.netloc, url.path, "ssl=verify-full", "")
    )
    origin = env.get("RENDER_EXTERNAL_URL") or env.get("CORS_ORIGINS", "")
    if not origin.startswith("https://"):
        raise ValueError("An HTTPS origin is required")
    env["CORS_ORIGINS"] = origin.rstrip("/")
    if env["CORS_ORIGINS"] == "https://medai-snd2.onrender.com":
        env["CORS_ORIGINS"] += ",https://medai-snehzadafiya.netlify.app"


if __name__ == "__main__":
    configure(os.environ)
    for command in (["alembic", "upgrade", "head"], ["app.seed"]):
        subprocess.run([sys.executable, "-m", *command], check=True)
    os.execv(
        sys.executable,
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "0.0.0.0",
            "--port",
            os.getenv("PORT", "10000"),
            "--no-access-log",
            "--no-proxy-headers",
        ],
    )
