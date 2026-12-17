"""Opt-in import of the bundled CC BY teaching document."""

import asyncio
import hashlib
from pathlib import Path

from sqlalchemy import select

from app.db.session import Session, engine
from app.models import Document
from app.rag.ingestion import enqueue

SAMPLE = Path(__file__).resolve().parents[2] / "data/sample_documents/health-basics.pdf"


async def seed():
    raw = SAMPLE.read_bytes()
    async with Session() as s:
        doc = await s.scalar(
            select(Document).where(
                Document.file_hash == hashlib.sha256(raw).hexdigest()
            )
        )
        if not doc:
            doc = await enqueue(
                s,
                None,
                SAMPLE.name,
                raw,
                None,
                "CC BY 4.0 · MedAI educational project. See data/SOURCES.md",
            )
        return doc


async def main():
    doc = await seed()
    print("Health Basics:", doc.processing_status)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
