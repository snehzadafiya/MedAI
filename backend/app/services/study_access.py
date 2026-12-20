"""Account opt-in and atomic quotas for the educational Gemini service."""

from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import StrictBool
from sqlalchemy import case, select, text, update
from sqlalchemy.dialects.postgresql import insert

from app.core.config import settings as cfg
from app.core.security import DB, Member, check_origin, now
from app.db.session import Session
from app.models import StudyBudget, User
from app.rag.topics import catalog
from app.schemas import Input

router = APIRouter(tags=["Study access"])
LIMIT = 20
# Use the database clock and timezone rules across all web workers, including DST.
CLOCK = text("""SELECT day, (day + 1)::timestamp AT TIME ZONE 'America/Los_Angeles' AS reset
FROM (SELECT (statement_timestamp() AT TIME ZONE 'America/Los_Angeles')::date AS day) AS quota""")


class Consent(Input):
    questions: StrictBool = False
    adult: StrictBool
    professional: StrictBool
    india: StrictBool


def credential(request):
    if request.headers.get("cf-ipcountry", "").upper() != "IN":
        return None
    if not cfg.study_server_key or not cfg.study_envelope:
        return None
    try:
        return (
            Fernet(cfg.study_server_key)
            .decrypt(cfg.study_envelope.encode())
            .decode("ascii")
        )
    except (InvalidToken, ValueError, TypeError):
        return None


async def quota(s, user):
    day, reset = (await s.execute(CLOCK)).one()
    total = await s.scalar(select(StudyBudget.used).where(StudyBudget.day == day)) or 0
    used = user.study_used if user.study_day == day else 0
    return dict(
        limit=LIMIT,
        remaining=max(0, LIMIT - used),
        resets_at=reset,
        shared_available=total < cfg.study_daily_budget,
    )


async def reserve(uid, *, questions=False):
    """Reserve both counters or neither. Commit before opening the external stream."""
    if not cfg.study_daily_budget:
        return "shared"
    async with Session() as s:
        day, _ = (await s.execute(CLOCK)).one()
        global_slot = (
            insert(StudyBudget)
            .values(day=day, used=1)
            .on_conflict_do_update(
                index_elements=[StudyBudget.day],
                set_={"used": StudyBudget.used + 1},
                where=StudyBudget.used < cfg.study_daily_budget,
            )
            .returning(StudyBudget.used)
        )
        if await s.scalar(global_slot) is None:
            return "shared"
        prior = case((User.study_day == day, User.study_used), else_=0)
        slot = (
            update(User)
            .where(
                User.id == uid,
                User.active.is_(True),
                User.study_accepted.is_not(None),
                User.study_questions.is_(True) if questions else True,
                prior < LIMIT,
            )
            .values(study_day=day, study_used=prior + 1, updated_at=User.updated_at)
            .returning(User.study_used)
        )
        if await s.scalar(slot) is None:
            return "personal"
        await s.commit()
        return None


@router.post("/study/consent", dependencies=[Depends(check_origin)], status_code=204)
async def consent(data: Consent, user: Member, request: Request, s: DB):
    if not (data.adult and data.professional and data.india and credential(request)):
        raise HTTPException(
            403, "Live Gemini is limited to eligible adult professionals in India."
        )
    user.study_questions = data.questions
    user.study_accepted = now()
    await s.commit()


@router.delete("/study/consent", dependencies=[Depends(check_origin)], status_code=204)
async def withdraw(user: Member, s: DB):
    user.study_questions = False
    user.study_accepted = None
    await s.commit()


@router.get("/study/topics")
async def public_topics():
    """Only the public summary edition is accessible to guests."""
    return [
        dict(title=r["title"], summary=r["summary"], url=r["url"], aliases=r["aliases"])
        for r in catalog().values()
    ]
