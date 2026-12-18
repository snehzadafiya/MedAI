import asyncio
import json
import re
from time import monotonic
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from app.core.config import settings as cfg
from app.core.security import DB, Member, now
from app.models import Citation, Conversation, Document, Message
from app.rag import guides as library
from app.rag.generator import generate, search_text
from app.rag.guides import GUIDE_HASH, PAGES, lesson, provider_options
from app.rag.retriever import retrieve
from app.rag.safety import notice, triage
from app.repositories.history import owned
from app.schemas import Chat

router = APIRouter(tags=["Chat"])


@router.get("/guides")
async def guides(s: DB, user: Member):
    status = await s.scalar(
        select(Document.processing_status).where(Document.file_hash == GUIDE_HASH)
    )
    return {
        "status": status,
        "questions": [
            {
                "topic": entry["topic"],
                "question": entry["question"],
                "gemini": page in library.LESSONS,
            }
            for page, entry in enumerate(PAGES, 1)
        ]
        if status == "ready"
        else [],
    }


async def prepare(s, user, data):
    options = provider_options(cfg)
    provider = data.provider or options["default"]
    if provider not in options["models"]:
        raise HTTPException(422, "Model is not configured")
    if data.conversation_id:
        c = await owned(s, user, data.conversation_id)
    else:
        c = Conversation(id=uuid4(), user_id=user.id, title="New chat")
        s.add(c)
    prior = list(
        (
            await s.scalars(
                select(Message)
                .where(Message.conversation_id == c.id)
                .order_by(Message.created_at.desc())
                .limit(10)
            )
        ).all()
    )
    replace = None
    if data.regenerate:
        if prior and prior[0].role == "assistant":
            replace = prior.pop(0)
        if not prior or prior[0].content != data.question or prior[0].role != "user":
            raise HTTPException(409, "Only the last response can be regenerated")
        prior.pop(0)
    else:
        if c.title == "New chat":
            c.title = " ".join(data.question.split())[:70]
        c.updated_at = now()
        await s.flush()
        s.add(
            Message(
                role="user",
                conversation_id=c.id,
                content=data.question,
                created_at=now(),
            )
        )
    history = [
        dict(role=m.role, content=m.content[:700])
        for m in reversed(prior)
        if m.outcome in (None, "answered") and not triage(m.content)
    ]
    await s.commit()
    return events(
        s, c, data, provider, data.language or user.preferred_language, history, replace
    )


async def events(s, c, data, provider, language, history, replace):
    education = provider == "education"
    if education:
        provider = "extractive"
    start = monotonic()
    yield {"type": "meta", "conversation_id": str(c.id)}
    outcome = triage(data.question)
    hits = []
    content = ""
    retrieval_ms = None
    model = None
    used = None
    try:
        async with asyncio.timeout(cfg.request_timeout):
            if not outcome:
                query = await search_text(provider, data.question, history)
                tick = monotonic()
                hits = await retrieve(s, query, data.document_id, data.page_number)
                await s.commit()  # release the connection during generation
                retrieval_ms = round((monotonic() - tick) * 1000, 2)
                if hits:
                    used = provider
                    model = cfg.providers.get(provider, "Source excerpts")
                    prepared = (
                        lesson(hits[0], data.question, language) if education else None
                    )
                    if prepared:
                        used = "gemini-prepared"
                        model = "Gemini · prepared explanation"
                        content = prepared
                        yield {"type": "delta", "text": content}
                    else:
                        async for line in generate(
                            provider, data.question, history, hits, language
                        ):
                            content += line
                            yield {"type": "delta", "text": line}
                outcome = "answered" if content else "unsupported"
    except Exception:
        await s.rollback()
        await s.refresh(c)
        outcome = "error"
        content = ""
    if not content:
        content = notice(outcome, language)
        yield {"type": "reset", "text": content}
    refs = []
    answer = Message(
        id=uuid4(),
        role="assistant",
        conversation_id=c.id,
        content=content.strip(),
        model_name=model,
        provider=used,
        outcome=outcome,
        retrieval_ms=retrieval_ms,
        best_score=hits[0].score if hits else None,
        response_time=round((monotonic() - start) * 1000, 2),
        created_at=now(),
    )
    if replace:
        await s.delete(replace)
    c.updated_at = now()
    s.add(answer)
    await s.flush()
    for i in sorted({int(v) for v in re.findall(r"\[(\d{1,3})\]", content)}):
        hit = hits[i - 1]
        s.add(
            Citation(
                message_id=answer.id,
                document_chunk_id=hit.id,
                citation_index=i,
                similarity_score=hit.score,
            )
        )
        refs.append(
            dict(
                index=i,
                title=hit.title,
                page=hit.page,
                score=hit.score,
                url=hit.url,
                excerpt=hit.text,
            )
        )
    await s.commit()
    yield dict(
        type="done",
        conversation_id=str(c.id),
        id=str(answer.id),
        role="assistant",
        content=answer.content,
        model_name=model,
        created_at=answer.created_at.isoformat(),
        outcome=outcome,
        citations=refs,
    )


@router.post("/chat")
async def chat(data: Chat, s: DB, user: Member):
    async for event in await prepare(s, user, data):
        if event["type"] == "done":
            return event


@router.post("/chat/stream", responses={200: {"content": {"text/event-stream": {}}}})
async def stream(data: Chat, s: DB, user: Member):
    source = await prepare(s, user, data)

    async def output():
        try:
            async for event in source:
                yield "data: " + json.dumps(event, ensure_ascii=False) + "\n\n"
        except Exception:
            yield 'data: {"type":"error","text":"Could not save this response. Reload the chat and retry."}\n\n'

    return StreamingResponse(
        output(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
