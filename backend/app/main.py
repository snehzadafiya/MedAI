import asyncio
import logging
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api import admin, auth, chat, history
from app.core.config import settings
from app.db.session import Session, engine
from app.middleware.limits import Limits
from app.rag.ingestion import worker
from app.services import study_access

logging.getLogger("uvicorn.access").disabled = True
logging.getLogger("httpx").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(worker())
    app.state.worker = task
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task
    await engine.dispose()


app = FastAPI(title="MedAI", version="1.0.0", lifespan=lifespan)
app.add_middleware(Limits)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["GET", "PATCH", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-MedAI"],
)
for module in (auth, history, chat, admin, study_access):
    app.include_router(module.router, prefix="/api/v1")


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        {"detail": "Invalid or missing fields. Check your input."}, status_code=422
    )


@app.get("/api/v1/health")
async def health():
    return {"status": "ok"}


@app.get("/api/v1/ready")
async def ready():
    try:
        async with Session() as s:
            dimension = await s.scalar(
                text(
                    "SELECT format_type(atttypid,atttypmod) FROM pg_attribute WHERE attrelid='document_chunks'::regclass AND attname='embedding'"
                )
            )
            if (
                dimension != f"vector({settings.embedding_dimension})"
                or app.state.worker.done()
            ):
                raise ValueError()
    except Exception:
        raise HTTPException(
            503, "Database, vector configuration or worker unavailable"
        ) from None
    return {"status": "ready"}


if settings.static_dir:
    ui = settings.static_dir.resolve(strict=True)

    @app.get("/", include_in_schema=False)
    @app.get("/chat", include_in_schema=False)
    @app.get("/chat/{conversation_id}", include_in_schema=False)
    @app.get("/settings", include_in_schema=False)
    @app.get("/login", include_in_schema=False)
    @app.get("/register", include_in_schema=False)
    @app.get("/admin", include_in_schema=False)
    @app.get("/admin/{section}", include_in_schema=False)
    async def frontend():
        return FileResponse(
            ui / "index.html",
            headers={
                "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
                "Referrer-Policy": "no-referrer",
            },
        )

    app.mount("/", StaticFiles(directory=ui), name="static")
