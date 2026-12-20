"""Opt-in import of the bundled CC BY teaching document."""

import asyncio
import hashlib
from pathlib import Path

from sqlalchemy import select

from app.db.session import Session, engine
from app.models import Document
from app.rag.guides import GUIDE
from app.rag.ingestion import enqueue
from app.rag.topics import seed_topics

SAMPLE = Path(__file__).resolve().parents[2] / "data/sample_documents/health-basics.pdf"


async def seed(pdf=SAMPLE):
    raw = pdf.read_bytes()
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
                pdf.name,
                raw,
                None,
                "MedAI · CC BY 4.0 · See data/SOURCES.md",
            )
        return doc


async def main():
    async with Session() as session:
        await seed_topics(session)
    for pdf in (SAMPLE, GUIDE):
        doc = await seed(pdf)
        print(doc.title, doc.processing_status)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
