"""Developer-only live study access. No raw Gemini credential enters the browser."""

import base64
import hashlib
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import Field, SecretStr

from app.core.config import settings as cfg
from app.core.security import Member, check_origin
from app.schemas import Input

router = APIRouter(tags=["Private study"])
COOKIE = "medai_study"
LIFETIME = 8 * 3600


class Unlock(Input):
    code: SecretStr = Field(min_length=44, max_length=44)
    confirmed: bool


def cipher():
    return Fernet(
        base64.urlsafe_b64encode(
            hashlib.sha256(("study-session:" + cfg.jwt_secret_key).encode()).digest()
        )
    )


def unlock_key(code):
    try:
        return Fernet(code).decrypt(cfg.study_envelope.encode()).decode("ascii")
    except (InvalidToken, ValueError, TypeError):
        return None


def available(request):
    return (
        bool(cfg.study_envelope)
        and request.headers.get("cf-ipcountry", "IN").upper() == "IN"
    )


def credential(request: Request, uid: UUID):
    if not available(request) or COOKIE not in request.cookies:
        return None
    try:
        payload = cipher().decrypt(request.cookies[COOKIE].encode(), ttl=LIFETIME)
        if payload[:16] == uid.bytes:
            return unlock_key(payload[16:])
    except (InvalidToken, ValueError):
        return None
    return None


@router.post("/study/unlock", dependencies=[Depends(check_origin)], status_code=204)
async def unlock(data: Unlock, user: Member, request: Request, response: Response):
    code = data.code.get_secret_value().encode()
    if not data.confirmed or not available(request) or not unlock_key(code):
        raise HTTPException(
            403, "Private study unavailable. Verify eligibility and your pass file."
        )
    response.set_cookie(
        COOKIE,
        cipher().encrypt(user.id.bytes + code).decode(),
        max_age=LIFETIME,
        path="/api/v1",
        httponly=True,
        secure=cfg.cookie_secure,
        samesite="strict",
    )


@router.post("/study/lock", dependencies=[Depends(check_origin)], status_code=204)
async def lock(user: Member, response: Response):
    response.delete_cookie(COOKIE, path="/api/v1")
