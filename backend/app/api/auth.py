import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.security import (
    DB,
    Member,
    check_origin,
    cookie_path,
    decode,
    digest,
    dummy,
    hash_password,
    issue,
    now,
    revoke,
    verify,
)
from app.models import RefreshSession, User
from app.rag.guides import provider_options
from app.schemas import Login, PasswordChange, Profile, PublicUser, Register
from app.services.study_access import credential, quota

router = APIRouter(tags=["Accounts"])


@router.get("/auth/registration-options")
async def registration_options(request: Request):
    return {"study_available": bool(credential(request))}


@router.post("/auth/register", status_code=201)
async def register(data: Register, s: DB, response: Response, request: Request):
    user = User(
        study_questions=bool(
            data.study_questions and data.study_eligible and credential(request)
        ),
        study_accepted=now() if data.study_eligible and credential(request) else None,
        email=data.email.lower(),
        full_name=data.full_name,
        password_hash=await hash_password(data.password),
    )
    s.add(user)
    try:
        await s.flush()
    except IntegrityError:
        raise HTTPException(409, "Unable to register this email") from None
    return await issue(s, user, response)


@router.post("/auth/login")
async def login(data: Login, s: DB, response: Response):
    user = await s.scalar(select(User).where(User.email == data.email.lower()))
    if (
        not await verify(user.password_hash if user else dummy, data.password)
        or not user
        or not user.active
    ):
        raise HTTPException(401, "Incorrect credentials or inactive account")
    return await issue(s, user, response)


@router.post("/auth/refresh", dependencies=[Depends(check_origin)])
async def refresh(s: DB, request: Request, response: Response):
    raw = request.cookies.get("refresh")
    uid, sid = decode(raw, "refresh")
    session = await s.get(RefreshSession, sid, with_for_update=True)
    user = await s.get(User, uid)
    if (
        not user
        or not user.active
        or not session
        or session.user_id != uid
        or session.revoked_at
        or session.expires_at <= now()
        or not secrets.compare_digest(session.token_hash, digest(raw))
    ):
        raise HTTPException(401, "Invalid refresh session")
    return await issue(s, user, response, session)


@router.post("/auth/logout", status_code=204, dependencies=[Depends(check_origin)])
async def logout(s: DB, request: Request, response: Response):
    raw = request.cookies.get("refresh")
    if raw:
        session = await s.scalar(
            select(RefreshSession)
            .where(RefreshSession.token_hash == digest(raw))
            .with_for_update()
        )
        if session:
            session.revoked_at = now()
        await s.commit()
    response.delete_cookie("refresh", path=cookie_path)
    response.delete_cookie("medai_study", path="/api/v1")


@router.get("/auth/me", response_model=PublicUser)
@router.get("/users/profile", response_model=PublicUser)
async def profile(user: Member):
    return user


@router.patch("/users/profile", response_model=PublicUser)
async def edit(data: Profile, user: Member, s: DB):
    for key, value in data.model_dump(exclude_none=True).items():
        setattr(user, key, value)
    await s.commit()
    return user


@router.post("/users/change-password", status_code=204)
async def password(data: PasswordChange, user: Member, s: DB):
    if not await verify(user.password_hash, data.current_password):
        raise HTTPException(400, "Incorrect current password")
    user.password_hash = await hash_password(data.new_password)
    await revoke(s, user.id)
    await s.commit()


@router.get("/providers")
async def providers(user: Member, request: Request, s: DB):
    options = provider_options(settings)
    options["models"]["library"] = "MedlinePlus"
    options["study_questions"] = user.study_questions
    options["study_enabled"] = bool(user.study_accepted)
    options["study_available"] = bool(credential(request))
    if options["study_available"]:
        options["quota"] = await quota(s, user)
        if user.study_accepted:
            options["models"]["study"] = "Gemini · live"
            options["default"] = "study"
    return options
