from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import delete, exists, select
from sqlalchemy.dialects.postgresql import insert

from app.core.security import DB, Member
from app.models import Conversation, Feedback, Message
from app.repositories.history import messages, owned
from app.schemas import Title, Vote

router = APIRouter(tags=["Conversations"])


@router.post("/conversations", status_code=201)
async def create(s: DB, user: Member, data: Title | None = None):
    c = Conversation(user_id=user.id, title=data.title if data else "New chat")
    s.add(c)
    await s.commit()
    return c


@router.get("/conversations")
async def history(
    s: DB,
    user: Member,
    q: str = Query("", max_length=120),
    limit: int = Query(40, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    stmt = select(Conversation).where(Conversation.user_id == user.id)
    if q:
        stmt = stmt.where(
            Conversation.title.icontains(q, autoescape=True)
            | exists().where(
                Message.conversation_id == Conversation.id,
                Message.content.icontains(q, autoescape=True),
            )
        )
    return (
        await s.scalars(
            stmt.order_by(Conversation.updated_at.desc()).limit(limit).offset(offset)
        )
    ).all()


@router.delete("/conversations", status_code=204)
async def clear(s: DB, user: Member):
    await s.execute(delete(Conversation).where(Conversation.user_id == user.id))
    await s.commit()


@router.get("/conversations/{key}")
async def get(key: UUID, s: DB, user: Member):
    return await owned(s, user, key)


@router.patch("/conversations/{key}")
async def rename(key: UUID, data: Title, s: DB, user: Member):
    c = await owned(s, user, key)
    c.title = data.title
    await s.flush()
    await s.refresh(c)
    await s.commit()
    return c


@router.delete("/conversations/{key}", status_code=204)
async def remove(key: UUID, s: DB, user: Member):
    c = await owned(s, user, key)
    await s.delete(c)
    await s.commit()


@router.get("/conversations/{key}/messages")
async def thread(
    key: UUID,
    s: DB,
    user: Member,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    await owned(s, user, key)
    return await messages(s, key, limit, offset)


@router.post("/messages/{key}/feedback")
async def vote(key: UUID, data: Vote, s: DB, user: Member):
    msg = await s.scalar(
        select(Message)
        .join(Conversation)
        .where(
            Message.id == key,
            Conversation.user_id == user.id,
            Message.role == "assistant",
        )
    )
    if not msg:
        raise HTTPException(404, "Message not found")
    stmt = (
        insert(Feedback)
        .values(user_id=user.id, message_id=key, **data.model_dump())
        .on_conflict_do_update(
            index_elements=["user_id", "message_id"], set_=data.model_dump()
        )
    )
    await s.execute(stmt)
    await s.commit()
    return data
