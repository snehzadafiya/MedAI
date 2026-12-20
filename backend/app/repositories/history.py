from fastapi import HTTPException
from sqlalchemy import select

from app.models import Chunk, Citation, Conversation, Document, Feedback, Message
from app.rag.guides import source_url
from app.rag.hybrid import google_link


async def owned(s, user, key):
    row = await s.scalar(
        select(Conversation).where(
            Conversation.id == key, Conversation.user_id == user.id
        )
    )
    if not row:
        raise HTTPException(404, "Chat not found")
    return row


async def messages(s, chat_id, limit, offset):
    rows = (
        await s.execute(
            select(Message, Feedback.rating)
            .outerjoin(Feedback, Feedback.message_id == Message.id)
            .where(Message.conversation_id == chat_id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(limit)
            .offset(offset)
        )
    ).all()
    if not rows:
        return []
    sources = await s.execute(
        select(
            Citation,
            Chunk.page_number,
            Document.title,
            Document.source_url,
            Chunk.content,
            Document.file_hash,
        )
        .join(Chunk, Citation.document_chunk_id == Chunk.id)
        .join(Document, Chunk.document_id == Document.id)
        .where(Citation.message_id.in_([row.id for row, _ in rows]))
        .order_by(Citation.citation_index)
    )
    grouped = {}
    for ref, page, title, url, excerpt, digest in sources:
        grouped.setdefault(ref.message_id, []).append(
            dict(
                index=ref.citation_index,
                page=page,
                title=title,
                url=source_url(digest, page, url),
                score=ref.similarity_score,
                excerpt=excerpt,
            )
        )
    return [
        dict(
            id=m.id,
            role=m.role,
            content=m.content,
            model_name=m.model_name,
            created_at=m.created_at,
            rating=vote,
            search_url=google_link(m.study_query)
            if m.study_query and not m.study_sources
            else None,
            citations=m.study_sources or grouped.get(m.id, []),
            outcome=m.outcome,
        )
        for m, vote in reversed(rows)
    ]
