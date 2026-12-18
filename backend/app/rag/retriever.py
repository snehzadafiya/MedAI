from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select

from app.core.config import settings as cfg
from app.models import Chunk, Document
from app.rag.embeddings import embed
from app.rag.guides import GUIDE_HASH, covers, source_url


@dataclass
class Hit:
    id: UUID
    title: str
    page: int
    text: str
    score: float
    url: str | None
    digest: str = ""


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
            Document.file_hash,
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
    hits = []
    for row in rows:
        hit = Hit(*row)
        if hit.score < cfg.min_similarity:
            continue
        if hit.digest == GUIDE_HASH and not covers(query, hit.score):
            if not hits:
                return []
            continue
        hit.url = source_url(hit.digest, hit.page, hit.url)
        hits.append(hit)
    return hits
