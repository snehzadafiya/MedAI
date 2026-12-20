import asyncio
import json
import re
from time import monotonic
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from app.core.config import settings as cfg
from app.core.security import DB, Member, now
from app.models import Citation, Conversation, Document, Message
from app.rag import guides as library
from app.rag import hybrid, live, topics
from app.rag.generator import generate, search_text
from app.rag.guides import GUIDE_HASH, PAGES, lesson, provider_options
from app.rag.retriever import retrieve
from app.rag.safety import notice, triage
from app.repositories.history import owned
from app.schemas import Chat
from app.services.study_access import credential, reserve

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


async def prepare(s, user, data, request):
    options = provider_options(cfg)
    provider = data.provider or options["default"]
    # Choose again on every request so location and consent changes take effect
    # even in a tab that was opened before the change.
    if not data.provider and not data.document_id and not data.page_number:
        if user.study_accepted and credential(request):
            provider = "study"
        elif cfg.study_envelope and data.question not in {
            *(item["question"] for item in PAGES),
            "How much sleep do adults need?",
            "How should I wash my hands?",
            "What are common signs of stroke?",
        }:
            provider = "library"
    key = None
    if provider in ("study", "library"):
        if provider == "study":
            key = credential(request)
            if not key or not user.study_accepted:
                raise HTTPException(
                    403, "Check Gemini eligibility in Settings or select MedlinePlus."
                )
        if data.document_id or data.page_number:
            raise HTTPException(422, "Study mode uses public MedlinePlus topics only.")
    elif provider not in options["models"]:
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
        dict(
            role=m.role,
            content=m.content[:700],
        )
        for m in reversed(prior)
        if m.outcome in (None, "answered") and not triage(m.content)
    ]
    if provider in ("study", "library"):
        # Never jump back across an unanswered, rejected or interrupted turn.
        # A previous assistant answer can mention an emergency in its source.
        latest = prior[0] if prior else None
        history = (
            [{"sources": latest.study_sources, "query": latest.study_query}]
            if latest and latest.role == "assistant" and latest.outcome == "answered"
            else []
        )
    await s.commit()
    return events(
        s,
        c,
        data,
        provider,
        data.language or user.preferred_language,
        history,
        replace,
        key,
        user.study_questions,
    )


async def events(
    s, c, data, provider, language, history, replace, key=None, questions=False
):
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
    rows = []
    labels = []
    study = provider in ("study", "library")
    question = ""
    link = None
    if study:
        corrected = await asyncio.to_thread(hybrid.repair, data.question)
        outcome = outcome or triage(corrected)
        language = live.language_for(data.question, language)
        if not outcome and (live.personal(data.question) or live.personal(corrected)):
            outcome = "restricted"
    try:
        async with asyncio.timeout(cfg.request_timeout):
            if study and not outcome:
                tick = monotonic()
                if key and questions:
                    question = hybrid.educational(data.question)
                    if (
                        question
                        and history
                        and history[-1].get("query")
                        and re.search(
                            r"\b(it|its|they|their|both|that|this|them)\b", question
                        )
                    ):
                        context = " ".join(hybrid.keywords(history[-1]["query"])[:6])
                        question = hybrid.educational(context + " " + question)
                    if not hybrid.keywords(question):
                        question = ""
                rows, labels = await topics.find(s, corrected, history)
                if (
                    question
                    and not set(hybrid.keywords(question)) <= hybrid.vocabulary()
                ):
                    # A weak vector result for a different drug must not be used as evidence.
                    rows = [
                        (row, score)
                        for row, score in rows
                        if any(
                            word in (row["title"] + " " + row["summary"]).lower()
                            for word in set(hybrid.keywords(question))
                            - hybrid.vocabulary()
                        )
                    ]
                await s.commit()
                retrieval_ms = round((monotonic() - tick) * 1000, 2)
                if not rows and key and questions and not question:
                    content = {
                        "en": "Please ask a short general question in English, naming the topic and leaving out personal details. For example, “How does sleep affect memory?”",
                        "hi": "कृपया विषय का नाम लिखें और निजी जानकारी न दें।",
                        "gu": "કૃપા કરીને વિષયનું નામ લખો અને વ્યક્તિગત માહિતી આપશો નહીં.",
                    }[language]
                    yield {"type": "reset", "text": content}
                if rows or question:
                    reason = (
                        await reserve(c.user_id, questions=bool(question))
                        if key
                        else "library"
                    )
                    if not reason and question and hybrid.difficult(question, rows):
                        link = hybrid.google_link(question)
                        rows.extend(await hybrid.reviews(question))
                        retrieval_ms = round((monotonic() - tick) * 1000, 2)
                    if reason and not rows:
                        content = {
                            "en": "Daily AI allowance reached. Please try again after the reset or ask about another library topic.",
                            "hi": "आज की सीमा पूरी हुई। बाद में फिर कोशिश करें।",
                            "gu": "આજની મર્યાદા પૂરી થઈ છે. પછી ફરી પ્રયાસ કરો.",
                        }[language]
                        yield {"type": "reset", "text": content}
                    stream = (
                        live.excerpts(rows, reason)
                        if reason
                        else live.stream_study(key, rows, labels, language, question)
                    )
                    async for used, line in stream:
                        if used == "clarify":
                            used = None
                            content = line
                            yield {"type": "reset", "text": content}
                            break
                        model = (
                            "Gemini 3.1 Flash-Lite · live"
                            if used == "study"
                            else "Source excerpts"
                        )
                        if not reason and used == "extractive" and content:
                            content = line
                            yield {"type": "reset", "text": line}
                        else:
                            content += line
                            yield {"type": "delta", "text": line}
                outcome = "answered" if content and used else "unsupported"
            elif not outcome:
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
        model = used = None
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
        study_query=question if question and (link or used == "study") else None,
        model_name=model,
        provider=used,
        outcome=outcome,
        retrieval_ms=retrieval_ms,
        best_score=rows[0][1] if rows else hits[0].score if hits else None,
        response_time=round((monotonic() - start) * 1000, 2),
        created_at=now(),
    )
    if replace:
        await s.delete(replace)
    c.updated_at = now()
    s.add(answer)
    await s.flush()
    for i in sorted({int(v) for v in re.findall(r"\[(\d{1,3})\]", content)}):
        if study:
            refs.append(live.reference(*rows[i - 1], i, labels))
            continue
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
    if study and refs:
        answer.study_sources = refs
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
        search_url=hybrid.google_link(answer.study_query)
        if answer.study_query and not refs
        else None,
    )


@router.post("/chat")
async def chat(data: Chat, s: DB, user: Member, request: Request):
    async for event in await prepare(s, user, data, request):
        if event["type"] == "done":
            return event


@router.post("/chat/stream", responses={200: {"content": {"text/event-stream": {}}}})
async def stream(data: Chat, s: DB, user: Member, request: Request):
    source = await prepare(s, user, data, request)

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
