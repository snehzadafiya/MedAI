import secrets
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select
from sqlalchemy.engine import make_url

from app.core.config import settings as cfg
from app.db.session import Session, engine
from app.main import app
from app.models import Chunk, Document, DocumentFile, User
from app.rag.embeddings import embed
from app.rag.ingestion import index, path
from app.seed import SAMPLE
from app.services import providers

pytestmark = pytest.mark.skipif(
    not make_url(cfg.database_url).database.endswith("_test"),
    reason="Requires isolated *_test database",
)


@pytest.fixture
async def clients():
    people = []
    async with (
        AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
            headers={"X-MedAI": "1"},
        ) as a,
        AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
            headers={"X-MedAI": "1"},
        ) as b,
    ):
        try:
            yield a, b, people
        finally:
            async with Session() as s:
                ids = select(User.id).where(User.email.in_(people))
                keys = list(
                    await s.scalars(
                        select(Document.id).where(Document.uploaded_by.in_(ids))
                    )
                )
                await s.execute(delete(Document).where(Document.id.in_(keys)))
                await s.execute(delete(User).where(User.email.in_(people)))
                await s.commit()
                for key in keys:
                    path(key).unlink(missing_ok=True)
            await engine.dispose()


prefix = "/api/v1"


async def register(c, people):
    email = f"{uuid4()}@example.org"
    people.append(email)
    payload = dict(email=email, password=secrets.token_urlsafe(18))
    r = await c.post(
        prefix + "/auth/register", json=dict(**payload, full_name="Test User")
    )
    assert r.status_code == 201, r.text
    c.headers["Authorization"] = "Bearer " + r.json()["access_token"]
    return payload


async def test_accounts(clients):
    a, b, people = clients
    assert (await a.get(prefix + "/auth/me")).status_code == 401
    p = await register(a, people)
    assert (
        await a.post(
            prefix + "/auth/register", json=dict(**p, full_name="Test", role="admin")
        )
    ).status_code == 422
    assert (await a.get(prefix + "/admin/users")).status_code == 403
    assert (await a.post(prefix + "/auth/login", json=p)).status_code == 200
    old = a.cookies.get("refresh")
    assert (
        await a.post(
            prefix + "/auth/refresh", headers={"Origin": "https://untrusted.invalid"}
        )
    ).status_code == 403
    r = await a.post(prefix + "/auth/refresh")
    assert r.status_code == 200 and a.cookies.get("refresh") != old
    b.cookies.set("refresh", old)
    assert (await b.post(prefix + "/auth/refresh")).status_code == 401
    a.headers["Authorization"] = "Bearer " + r.json()["access_token"]
    assert (
        await a.patch(prefix + "/users/profile", json={"preferred_language": "gu"})
    ).json()["preferred_language"] == "gu"
    assert (
        await a.post(
            prefix + "/users/change-password",
            json={
                "current_password": p["password"],
                "new_password": secrets.token_urlsafe(),
            },
        )
    ).status_code == 204
    assert (await a.get(prefix + "/auth/me")).status_code == 401


async def test_validation_and_account_control(clients):
    a, b, people = clients
    pa = await register(a, people)
    await register(b, people)
    async with Session() as s:
        user = await s.scalar(select(User).where(User.email == pa["email"]))
        user.role = "admin"
        await s.commit()
    profile = (await b.get(prefix + "/users/profile")).json()
    assert "password_hash" not in profile
    assert (
        await a.patch(prefix + "/admin/users/" + profile["id"], json={"active": False})
    ).status_code == 200
    assert (await b.get(prefix + "/conversations")).status_code == 401
    assert (await a.get(prefix + "/conversations?limit=0")).status_code == 422
    assert (await a.post(prefix + "/chat", json={"question": "  "})).status_code == 422
    assert (await a.post(prefix + "/auth/logout")).status_code == 204
    assert (await a.get(prefix + "/users/profile")).status_code == 401


async def test_isolation(clients):
    a, b, people = clients
    for c in (a, b):
        await register(c, people)
    result = await a.post(prefix + "/chat", json={"question": "I cannot breathe"})
    assert result.status_code == 200, result.text
    r = result.json()
    assert r["outcome"] == "urgent" and not r["citations"]
    uri = prefix + "/conversations/" + r["conversation_id"]
    feedback = prefix + "/messages/" + r["id"] + "/feedback"
    assert (await a.post(feedback, json={"rating": 1})).status_code == 200
    assert (await b.post(feedback, json={"rating": -1})).status_code == 404
    assert (await b.get(uri + "/messages")).status_code == 404
    assert (await b.delete(uri)).status_code == 404
    assert (await b.patch(uri, json={"title": "Not mine"})).status_code == 404
    assert (await a.patch(uri, json={"title": "Saved"})).json()["title"] == "Saved"
    assert len((await a.get(prefix + "/conversations?q=Saved")).json()) == 1
    assert (await a.delete(uri)).status_code == 204
    assert (await a.get(uri)).status_code == 404


async def test_rag_and_admin(clients, monkeypatch):
    a, b, people = clients
    p = await register(a, people)
    async with Session() as s:
        u = await s.scalar(select(User).where(User.email == p["email"]))
        u.role = "admin"
        await s.commit()
    url = prefix + "/admin/documents"

    async def upload(raw):
        return await a.post(
            url + "/upload",
            files={"file": ("test.pdf", raw, "application/pdf")},
            data={"source_license": "CC BY 4.0"},
        )

    assert (await upload(b"bad")).status_code == 422
    raw = SAMPLE.read_bytes() + str(uuid4()).encode()
    result = await upload(raw)
    assert result.status_code == 202, result.text
    assert (await upload(raw)).status_code == 409
    key = result.json()["id"]
    if cfg.store_pdfs_in_db:
        async with Session() as s:
            assert (
                await s.scalar(
                    select(DocumentFile.content).where(DocumentFile.document_id == key)
                )
                == raw
            )
        assert not path(key).exists()
    await index(key)
    detail = (await a.get(url + "/" + key)).json()
    assert detail["document"]["processing_status"] == "ready", detail
    assert len(detail["chunks"]) == 4
    assert len((await embed(["handwashing"]))[0]) == cfg.embedding_dimension
    monkeypatch.setattr(cfg, "google_api_key", secrets.token_hex())

    async def fake(*args):
        yield "Wash hands with soap [1]."

    monkeypatch.setattr(providers, "stream", fake)
    body = {
        "provider": "gemini",
        "question": "How should I wash my hands?",
        "document_id": key,
        "page_number": 3,
    }
    r = await a.post(prefix + "/chat/stream", json=body)
    assert '"type": "delta"' in r.text and '"page": 3' in r.text, r.text
    r = await a.post(prefix + "/chat", json=body)
    assert r.json()["citations"][0]["title"] == "Health Basics", r.text
    body.update(conversation_id=r.json()["conversation_id"], regenerate=True)
    assert (await a.post(prefix + "/chat", json=body)).status_code == 200

    async def unavailable(*args):
        raise RuntimeError("test failure must never reach the client")
        yield ""

    monkeypatch.setattr(providers, "stream", unavailable)
    failed = await a.post(prefix + "/chat", json=body)
    assert failed.status_code == 200 and failed.json()["outcome"] == "error", (
        failed.text
    )
    assert "test failure" not in failed.text
    analytics = await a.get(prefix + "/admin/analytics")
    assert analytics.status_code == 200 and "How should I wash" not in analytics.text
    assert analytics.json()["outcomes"]["error"] >= 1
    assert (await a.delete(url + "/" + key)).status_code == 204
    async with Session() as s:
        assert not await s.scalar(select(Chunk.id).where(Chunk.document_id == key))
        assert not await s.scalar(
            select(DocumentFile.id).where(DocumentFile.document_id == key)
        )
