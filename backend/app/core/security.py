import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Annotated
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings as cfg
from app.db.session import db
from app.models import RefreshSession, User

DB = Annotated[AsyncSession, Depends(db)]
hasher = PasswordHasher()
# Serialize memory-hard operations so a burst of logins fits small instances.
password_pool = ThreadPoolExecutor(max_workers=1)


async def hash_password(password):
    return await asyncio.get_running_loop().run_in_executor(
        password_pool, hasher.hash, password
    )


dummy = hasher.hash(str(uuid4()))
cookie_path = "/api/v1/auth"


def now():
    return datetime.now(UTC)


def digest(value):
    return sha256(value.encode()).hexdigest()


async def verify(hashed, password):
    try:
        return await asyncio.get_running_loop().run_in_executor(
            password_pool, hasher.verify, hashed, password
        )
    except VerificationError:
        return False


def encode(uid, sid, kind, expires):
    return jwt.encode(
        dict(
            sub=str(uid),
            sid=str(sid),
            jti=str(uuid4()),
            iat=now(),
            exp=expires,
            kind=kind,
        ),
        cfg.jwt_secret_key,
        algorithm="HS256",
    )


def decode(raw, kind):
    try:
        data = jwt.decode(
            raw or "",
            cfg.jwt_secret_key,
            algorithms=["HS256"],
            options={"require": ["exp", "iat", "sub", "sid", "kind"]},
        )
        if data["kind"] != kind:
            raise ValueError()
        return UUID(data["sub"]), UUID(data["sid"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(401, "Session expired. Please sign in again.") from None


async def issue(s, user, response: Response, session=None):
    if not session:
        session = RefreshSession(
            id=uuid4(),
            user_id=user.id,
            expires_at=now() + timedelta(days=cfg.refresh_token_expire_days),
        )
        s.add(session)
    refresh = encode(user.id, session.id, "refresh", session.expires_at)
    session.token_hash = digest(refresh)
    access = encode(
        user.id,
        session.id,
        "access",
        min(
            session.expires_at,
            now() + timedelta(minutes=cfg.access_token_expire_minutes),
        ),
    )
    await s.commit()
    response.set_cookie(
        "refresh",
        refresh,
        httponly=True,
        secure=cfg.cookie_secure,
        samesite="strict",
        path=cookie_path,
        expires=session.expires_at.astimezone(UTC),
    )
    return {"access_token": access, "token_type": "bearer"}


async def current(
    s: DB,
    token: Annotated[
        HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
    ],
):
    uid, sid = decode(token.credentials if token else "", "access")
    user = await s.scalar(
        select(User)
        .join(RefreshSession)
        .where(
            User.id == uid,
            User.active,
            RefreshSession.id == sid,
            RefreshSession.revoked_at.is_(None),
            RefreshSession.expires_at > now(),
        )
    )
    if not user:
        raise HTTPException(401, "Session inactive")
    return user


Member = Annotated[User, Depends(current)]


def admin(user: Member):
    if user.role != "admin":
        raise HTTPException(403, "Administrator access required")
    return user


Admin = Annotated[User, Depends(admin)]


def check_origin(request: Request):
    origin = request.headers.get("origin")
    if request.headers.get("x-medai") != "1" or (
        origin and origin not in cfg.cors_origins.split(",")
    ):
        raise HTTPException(403, "Invalid request origin")


async def revoke(s, uid):
    await s.execute(
        update(RefreshSession)
        .where(RefreshSession.user_id == uid, RefreshSession.revoked_at.is_(None))
        .values(revoked_at=now())
    )
