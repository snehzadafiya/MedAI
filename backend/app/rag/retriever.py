from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select

from app.core.config import settings as cfg
from app.models import Chunk, Document
from app.rag.embeddings import embed


@dataclass
class Hit:
    id: UUID
    title: str
    page: int
    text: str
    score: float
    url: str | None


async def retrieve(s, query, document_id=None, page_number=None):
    vector = (await embed([query]))[0]
    distance = Chunk.embedding.cosine_distance(vector)
    stmt = (
        select(
            Chunk.id,
            Document.title,
            Chunk.page_number,
            Chunk.content,
            (1 - distance).label("score"),
            Document.source_url,
        )
        .join(Document)
        .where(
            Document.processing_status == "ready",
            Chunk.embedding_model == cfg.embedding_model,
        )
    )
    if document_id:
        stmt = stmt.where(Chunk.document_id == document_id)
    if page_number:
        stmt = stmt.where(Chunk.page_number == page_number)
    rows = await s.execute(stmt.order_by(distance).limit(cfg.rag_top_k))
    return [Hit(*row) for row in rows if row.score >= cfg.min_similarity]
