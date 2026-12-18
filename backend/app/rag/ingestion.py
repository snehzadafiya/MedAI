import asyncio
import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pymupdf
from fastapi import HTTPException
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError

from app.core.config import settings as cfg
from app.db.session import Session
from app.models import Chunk, Document, DocumentFile
from app.rag.chunking import clean, split_pages
from app.rag.embeddings import embed
from app.rag.guides import GUIDE_HASH, guide_text

# Serialize access to MuPDF. Never use a user-provided filename as a path.
pdf_pool = ThreadPoolExecutor(max_workers=1)
jobs_available = asyncio.Event()
pymupdf.TOOLS.mupdf_display_errors(False)
pymupdf.TOOLS.mupdf_display_warnings(False)


def path(key):
    return cfg.upload_dir / f"{key}.pdf"


def extract(raw):
    if not raw.startswith(b"%PDF-") or b"%%EOF" not in raw[-2048:]:
        raise ValueError("Invalid PDF")
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        if (
            doc.needs_pass
            or not doc.is_pdf
            or doc.is_repaired
            or not 1 <= len(doc) <= 500
            or doc.embfile_count()
        ):
            raise ValueError("Unsupported PDF")
        pages = []
        total = 0
        for page in doc:
            text = clean(page.get_text("text", sort=True))
            total += len(text)
            if total > 4000000 or len(text) > 60000:
                raise ValueError("Too much text")
            pages.append(text)
        if total < 30:
            raise ValueError("No readable text")
        return clean(doc.metadata.get("title", ""))[:200], pages


async def parse(raw):
    return await asyncio.get_running_loop().run_in_executor(pdf_pool, extract, raw)


async def enqueue(s, uid, filename, raw, url, license):
    if not 0 < len(raw) <= cfg.max_upload_size_mb * 1024**2:
        raise HTTPException(413, "Invalid file size")
    digest = hashlib.sha256(raw).hexdigest()
    if await s.scalar(select(Document.id).where(Document.file_hash == digest)):
        raise HTTPException(409, "PDF already uploaded")
    try:
        title, pages = await parse(raw)
    except Exception:
        raise HTTPException(
            422,
            "Use a readable, unencrypted text PDF of up to 500 pages without attachments.",
        ) from None
    doc = Document(
        id=uuid4(),
        title=title or Path(filename).stem,
        filename=filename,
        file_hash=digest,
        source_url=url,
        source_license=license,
        file_size=len(raw),
        total_pages=len(pages),
        uploaded_by=uid,
    )
    s.add(doc)
    try:
        await s.flush()
        if cfg.store_pdfs_in_db:
            s.add(DocumentFile(document_id=doc.id, content=raw))
        else:
            cfg.upload_dir.mkdir(parents=True, exist_ok=True)
            await asyncio.to_thread(path(doc.id).write_bytes, raw)
        await s.commit()
        jobs_available.set()
    except IntegrityError:
        await s.rollback()
        raise HTTPException(409, "Duplicate document") from None
    except Exception:
        if not cfg.store_pdfs_in_db:
            path(doc.id).unlink(missing_ok=True)
        raise
    return doc


async def index(key):
    async with Session() as s:
        try:
            doc = await s.get(Document, key, with_for_update=True)
            if not doc or doc.processing_status != "queued":
                return
            doc.processing_status = "indexing"
            doc.progress = 1
            await s.execute(delete(Chunk).where(Chunk.document_id == key))
            await s.commit()
            if cfg.store_pdfs_in_db:
                raw = await s.scalar(
                    select(DocumentFile.content).where(DocumentFile.document_id == key)
                )
            else:
                raw = await asyncio.to_thread(path(key).read_bytes)
            if hashlib.sha256(raw).hexdigest() != doc.file_hash:
                raise ValueError("File changed")
            _, pages = await parse(raw)
            if doc.file_hash == GUIDE_HASH:
                pages = guide_text(pages)
            parts = await asyncio.to_thread(split_pages, pages)
            for i in range(0, len(parts), cfg.batch_size):
                batch = parts[i : i + cfg.batch_size]
                vectors = await embed([p["content"] for p in batch])
                for p, v in zip(batch, vectors, strict=True):
                    s.add(
                        Chunk(
                            document_id=key,
                            embedding_model=cfg.embedding_model,
                            embedding=v,
                            **p,
                        )
                    )
                doc.progress = min(99, int(100 * (i + len(batch)) / len(parts)))
                await s.commit()
            doc.progress = 100
            doc.processing_status = "ready"
            await s.commit()
        except Exception as err:
            await s.rollback()
            await s.execute(delete(Chunk).where(Chunk.document_id == key))
            await s.execute(
                update(Document)
                .where(Document.id == key)
                .values(
                    processing_status="failed",
                    error=f"Indexing failed ({type(err).__name__}). Check text safety, model and storage.",
                )
            )
            await s.commit()


async def worker():
    # One worker in the single-process Compose API. Recover interrupted batches on restart.
    async with Session() as s:
        await s.execute(
            update(Document)
            .where(Document.processing_status == "indexing")
            .values(processing_status="queued")
        )
        await s.commit()
    while True:
        try:
            jobs_available.clear()
            async with Session() as s:
                key = await s.scalar(
                    select(Document.id)
                    .where(Document.processing_status == "queued")
                    .order_by(Document.created_at)
                    .limit(1)
                )
            if key:
                await index(key)
            else:
                # A second process (e.g. the seed command) cannot signal this event.
                # Leave long gaps for a serverless database to suspend when idle.
                try:
                    await asyncio.wait_for(
                        jobs_available.wait(), 1800 if cfg.store_pdfs_in_db else 2
                    )
                except TimeoutError:
                    pass
        except Exception:
            await asyncio.sleep(5)
