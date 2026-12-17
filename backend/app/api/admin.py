import asyncio
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Form, HTTPException, Query, UploadFile
from pydantic import HttpUrl
from sqlalchemy import func, select

from app.core.config import settings as cfg
from app.core.security import DB, Admin, revoke
from app.models import Chunk, Conversation, Document, Feedback, Message, User
from app.rag.ingestion import enqueue, jobs_available, path
from app.schemas import Account, PublicUser

router = APIRouter(prefix="/admin", tags=["Administration"])
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]


@router.post("/documents/upload", status_code=202)
async def upload(
    s: DB,
    user: Admin,
    file: UploadFile,
    source_license: Annotated[str, Form(min_length=1, max_length=240)],
    source_url: Annotated[HttpUrl | None, Form()] = None,
):
    name = Path((file.filename or "").replace(chr(92), "/")).name
    if (
        not name.lower().endswith(".pdf")
        or len(name) > 240
        or file.content_type != "application/pdf"
    ):
        raise HTTPException(415, "Only PDF documents are allowed")
    if not source_license.strip():
        raise HTTPException(422, "Specify source licensing")
    raw = await file.read(cfg.max_upload_size_mb * 1024**2 + 1)
    return await enqueue(
        s,
        user.id,
        name,
        raw,
        str(source_url) if source_url else None,
        source_license.strip(),
    )


@router.get("/documents")
async def documents(
    s: DB,
    user: Admin,
    q: str = Query("", max_length=100),
    status: Literal["queued", "indexing", "ready", "failed"] | None = None,
    limit: Limit = 25,
    offset: Offset = 0,
):
    stmt = select(Document)
    if q:
        stmt = stmt.where(
            Document.title.icontains(q, autoescape=True)
            | Document.filename.icontains(q, autoescape=True)
        )
    if status:
        stmt = stmt.where(Document.processing_status == status)
    return (
        await s.scalars(
            stmt.order_by(Document.created_at.desc()).limit(limit).offset(offset)
        )
    ).all()


async def document(s, key, lock=False):
    doc = await s.get(Document, key, with_for_update=lock)
    if not doc:
        raise HTTPException(404, "Document not found")
    if lock and doc.processing_status == "indexing":
        raise HTTPException(409, "Indexing in progress")
    return doc


@router.get("/documents/{key}")
async def preview(s: DB, user: Admin, key: UUID, limit: Limit = 5, offset: Offset = 0):
    doc = await document(s, key)
    rows = await s.execute(
        select(
            Chunk.page_number, Chunk.content, Chunk.embedding_model, Chunk.chunk_index
        )
        .where(Chunk.document_id == key)
        .order_by(Chunk.chunk_index)
        .offset(offset)
        .limit(limit)
    )
    return {"document": doc, "chunks": rows.mappings().all()}


@router.post("/documents/{key}/reindex", status_code=202)
async def reindex(s: DB, user: Admin, key: UUID):
    doc = await document(s, key, True)
    if doc.processing_status != "failed":
        raise HTTPException(409, "Only failed documents can be retried")
    doc.progress = 0
    doc.error = None
    doc.processing_status = "queued"
    await s.commit()
    jobs_available.set()
    return doc


@router.delete("/documents/{key}", status_code=204)
async def remove(s: DB, user: Admin, key: UUID):
    doc = await document(s, key, True)
    await s.delete(doc)
    await s.commit()
    if not cfg.store_pdfs_in_db:
        await asyncio.to_thread(path(key).unlink, missing_ok=True)


@router.get("/users", response_model=list[PublicUser])
async def users(
    s: DB,
    user: Admin,
    q: str = Query("", max_length=100),
    role: Literal["admin", "user"] | None = None,
    active: bool | None = None,
    limit: Limit = 25,
    offset: Offset = 0,
):
    stmt = select(User)
    if q:
        stmt = stmt.where(
            User.full_name.icontains(q, autoescape=True)
            | User.email.icontains(q, autoescape=True)
        )
    if role:
        stmt = stmt.where(User.role == role)
    if active is not None:
        stmt = stmt.where(User.active == active)
    return (
        await s.scalars(
            stmt.order_by(User.created_at.desc()).offset(offset).limit(limit)
        )
    ).all()


@router.patch("/users/{key}", response_model=PublicUser)
async def manage(s: DB, user: Admin, key: UUID, data: Account):
    if user.id == key:
        raise HTTPException(409, "Self-management is disabled")
    target = await s.get(User, key, with_for_update=True)
    if not target:
        raise HTTPException(404, "Account not found")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(target, field, value)
    await revoke(s, key)
    await s.commit()
    return target


@router.get("/analytics")
async def analytics(s: DB, user: Admin):
    totals = {}
    for cls in (User, Conversation, Message, Document, Chunk):
        totals[cls.__tablename__] = await s.scalar(
            select(func.count()).select_from(cls)
        )

    def counts(column):
        return select(column, func.count()).where(column.is_not(None)).group_by(column)

    for field, col in (
        ("feedback", Feedback.rating),
        ("indexing", Document.processing_status),
        ("providers", Message.provider),
        ("outcomes", Message.outcome),
    ):
        totals[field] = dict((await s.execute(counts(col))).tuples().all())
    stats = await s.execute(
        select(
            func.avg(Message.response_time),
            func.avg(Message.retrieval_ms),
            func.avg(Message.best_score),
        )
    )
    totals["latency"], totals["retrieval"], totals["similarity"] = stats.one()
    n = sum(totals["outcomes"].values())
    for kind in ("unsupported", "error"):
        totals[kind + "_rate"] = (
            round(100 * totals["outcomes"].get(kind, 0) / n, 2) if n else None
        )
    day = func.date(func.timezone("UTC", Message.created_at))
    rows = await s.execute(
        select(
            day.label("day"),
            func.count().filter(Message.role == "user").label("queries"),
            func.avg(Message.response_time).label("latency"),
        )
        .group_by(day)
        .order_by(day.desc())
        .limit(30)
    )
    totals["daily"] = list(reversed(rows.mappings().all()))
    return totals
