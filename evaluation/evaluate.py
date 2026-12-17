"""Run on a dedicated migrated *_eval database without an API worker."""

import os
import sys
import json
import re
import asyncio
import secrets
import statistics
from time import perf_counter
from pathlib import Path
from uuid import uuid4
from sqlalchemy.engine import make_url
from sqlalchemy import delete
from importlib.metadata import version

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "backend"))
from app.seed import seed
from app.db.session import Session, engine
from app.models import User, Document
from app.core.config import settings as cfg
from app.rag.ingestion import index
from app.rag.retriever import retrieve
from app.api.chat import prepare
from app.schemas import Chat
from app.core.security import hasher


def words(s):
    stop = {
        "for",
        "the",
        "an",
        "is",
        "to",
        "of",
        "in",
        "and",
        "a",
        "with",
        "at",
        "from",
    }
    return set(re.findall(r"\w+", s.lower())) - stop


def overlap(target, text):
    keys = words(target)
    return len(keys & words(text)) / max(1, len(keys))


def avg(values):
    return round(statistics.mean(values), 4) if values else None


async def run():
    if not make_url(cfg.database_url).database.endswith("_eval"):
        raise SystemExit("Use a dedicated database ending in _eval.")
    provider = os.getenv("EVAL_PROVIDER", "extractive")
    doc = await seed()
    if doc.processing_status == "queued":
        await index(doc.id)
    rows = []
    async with Session() as s:
        if (await s.get(Document, doc.id)).processing_status != "ready":
            raise RuntimeError("Index unavailable")
        user = User(
            full_name="Evaluation",
            email=f"{uuid4()}@example.org",
            password_hash=hasher.hash(secrets.token_hex()),
        )
        s.add(user)
        await s.commit()
        uid = user.id
        try:
            await retrieve(s, "sleep", doc.id)
            for item in json.loads((HERE / "dataset.json").read_text(encoding="utf-8")):
                question = item["question"]
                body = Chat(
                    question=question,
                    document_id=doc.id,
                    language=item["language"],
                    provider=provider,
                )
                start = perf_counter()
                events = [e async for e in await prepare(s, user, body)]
                elapsed = round(1000 * (perf_counter() - start), 2)
                event = events[-1]
                answer = event["content"]
                pages = [c["page"] for c in event["citations"]]
                expected = item["page"]
                row = dict(
                    question=question,
                    outcome=event["outcome"],
                    latency_ms=elapsed,
                    cited_pages=pages,
                    expected_page=expected,
                    answer=answer,
                    passed=event["outcome"] == item["outcome"]
                    and (expected in pages if expected else not pages),
                )
                if expected:
                    hits = await retrieve(s, question, doc.id)
                    retrieved = [hit.page for hit in hits]
                    context = " ".join(ref["excerpt"] for ref in event["citations"])
                    row.update(
                        retrieved_pages=retrieved,
                        context_precision=retrieved.count(expected) / max(1, len(hits)),
                        context_recall=int(expected in retrieved),
                        precision_at_k=retrieved.count(expected) / cfg.rag_top_k,
                        precision_at_1=int(retrieved[:1] == [expected]),
                        citation_correctness=pages.count(expected) / max(1, len(pages)),
                        answer_relevance=overlap(item["reference"], answer),
                        faithfulness=overlap(
                            re.sub(
                                r"^\*\*From the indexed source\*\*|\[\d+\]", "", answer
                            ),
                            context,
                        ),
                    )
                rows.append(row)
        finally:
            await s.rollback()
            await s.execute(delete(User).where(User.id == uid))
            await s.commit()
    metrics = {
        k: avg([r[k] for r in rows if k in r])
        for k in (
            "context_precision",
            "context_recall",
            "precision_at_k",
            "precision_at_1",
            "citation_correctness",
            "answer_relevance",
            "faithfulness",
            "latency_ms",
        )
    }
    metrics["unsupported_rate"] = avg(
        [int(r["outcome"] == "unsupported") for r in rows]
    )
    metrics["passed"] = sum(r["passed"] for r in rows)
    info = dict(
        provider=provider,
        model=cfg.providers.get(provider, "Source excerpts"),
        embedding=Path(cfg.embedding_model).name,
        dimensions=cfg.embedding_dimension,
        k=cfg.rag_top_k,
        threshold=cfg.min_similarity,
        chunk_size=cfg.chunk_size,
        overlap=cfg.chunk_overlap,
        transformers=version("sentence-transformers"),
        corpus_sha256=doc.file_hash,
    )
    output = {"configuration": info, "metrics": metrics, "cases": rows}
    (HERE / "results.json").write_text(
        json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(metrics)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(run())
