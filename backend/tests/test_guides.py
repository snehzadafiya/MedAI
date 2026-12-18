import hashlib
import json
from pathlib import Path
from runpy import run_path
from uuid import uuid4

import httpx
import pytest

from app.rag import guides
from app.rag.ingestion import extract
from app.rag.retriever import Hit
from app.rag.safety import allowed, triage


def test_guide_pages():
    title, pages = extract(guides.GUIDE.read_bytes())
    assert title == "Health Guide"
    assert len(guides.guide_text(pages)) == 18
    for number, item in enumerate(guides.PAGES, 1):
        assert guides.source_url(guides.GUIDE_HASH, number, None) == item["url"]
        assert guides.source_url("other", number, None) is None
        assert triage(item["question"]) is None
        assert allowed(item["answer"] + " [1]", 1)
    with pytest.raises(ValueError):
        guides.guide_text(pages[::-1])


def test_prepared_matches_only_reviewed_question(monkeypatch, tmp_path):
    path = tmp_path / "test.json"
    text = guides.PAGES[0]["answer"]
    data = {
        "model": "gemini-3.1-flash-lite",
        "source": hashlib.sha256(guides.manifest).hexdigest(),
        "answers": [text, text + " [77]"],
    }
    path.write_text(json.dumps(data))
    lessons = guides.load_lessons(path)
    assert lessons == {1: text}
    monkeypatch.setattr(guides, "LESSONS", lessons)
    hit = Hit(
        uuid4(), "Health Guide", 1, guides.PAGE_TEXT[0], 0.9, None, guides.GUIDE_HASH
    )
    assert guides.lesson(hit, "What is diabetes?", "en") == text + " [1]"
    assert not guides.lesson(hit, "What is diabetes? My name is Sue", "en")
    assert not guides.lesson(hit, "What is diabetes?", "hi")
    hit.digest = "untrusted"
    assert not guides.lesson(hit, "What is diabetes?", "en")
    data["source"] = "changed"
    path.write_text(json.dumps(data))
    assert not guides.load_lessons(path)


def test_draft_request_only_contains_fixed_public_inputs():
    prepare = run_path(
        str(Path(__file__).resolve().parents[2] / "scripts/prepare_lessons.py")
    )["prepare"]

    def handler(request):
        assert request.url.host == "generativelanguage.googleapis.com"
        message = json.loads(request.content)["contents"][0]["parts"][0]["text"]
        assert json.loads(message) == [
            {"question": e["question"], "source": e["answer"]} for e in guides.PAGES
        ]
        parts = [{"text": json.dumps([e["answer"] for e in guides.PAGES])}]
        return httpx.Response(200, json={"candidates": [{"content": {"parts": parts}}]})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert len(prepare(client, uuid4().hex)["answers"]) == 18


def test_unsupported():
    assert not guides.covers("Is there a cure for diabetes?", 0.95)
    assert not guides.covers("What is a migraine?", 0.39)
    assert guides.covers("What is diabetes?", 0.7)
