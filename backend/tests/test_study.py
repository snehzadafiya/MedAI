import json

import httpx
import pytest

from app.rag import live, topics


def test_context_and_privacy():
    _, urls, labels = topics.context(
        "Please compare type 1 and type 2 diabetes for reader private-canary", []
    )
    assert len(urls) == 2
    rows = [(topics.catalog()[url], 0.8) for url in urls]
    assert "private-canary" not in json.dumps(live.payload(rows, labels, "en"))
    prior = [
        {
            "sources": [
                live.reference(row, score, i, labels)
                for i, (row, score) in enumerate(rows, 1)
            ]
        }
    ]
    _, next_urls, focus = topics.context("Explain both in a table", prior)
    assert next_urls == urls and any("table" in x for x in focus)
    assert live.personal("My result was high")
    assert live.language_for("Explain in Gujarati", "en") == "gu"
    assert live.language_for("मधुमेह क्या है?", "en") == "hi"
    assert topics.named(topics.local_query("માઇગ્રેન શું છે?"))
    assert not live.safe_line("Invented claim [3]", 2)
    assert not live.safe_line("Take 100 mg [1]", 1)


@pytest.mark.parametrize("status", [200, 429, 503])
async def test_gemini_stream_and_fallback(monkeypatch, status):
    def handle(req):
        assert req.url.host == "generativelanguage.googleapis.com"
        assert "x-goog-api-key" in req.headers
        assert "key=" not in str(req.url)
        wire = 'data: {"candidates":[{"content":{"parts":[{"text":"A cited sentence [1]"}]}}]}\n\n'
        return httpx.Response(status, text=wire)

    factory = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: factory(transport=httpx.MockTransport(handle), **kw),
    )
    rows = [(topics.catalog()[topics.named("migraine")[0]], 0.9)]
    parts = [p async for p in live.stream_study("test", rows, ["overview"], "en")]
    expected = "study" if status == 200 else "extractive"
    assert parts[0][0] == expected and "[1]" in parts[0][1]


async def test_change_of_subject():
    from app.rag.generator import search_text

    history = [{"role": "user", "content": "causes of diabetes"}]
    assert (
        await search_text("extractive", "causes of headache", history)
        == "causes of headache"
    )


@pytest.mark.parametrize("last,expected", [("B [1]", "study"), ("B [9]", "extractive")])
async def test_live_sections_and_interrupted_answer(monkeypatch, last, expected):
    def handle(req):
        text = "A [1]\n\n**Types**\n" + last
        data = {"candidates": [{"content": {"parts": [{"text": text}]}}]}
        return httpx.Response(200, text="data: " + json.dumps(data) + "\n\n")

    factory = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: factory(transport=httpx.MockTransport(handle), **kw),
    )
    rows = [(topics.catalog()[topics.named("diabetes")[0]], 0.9)]
    parts = [p async for p in live.stream_study("test", rows, ["causes"], "en")]
    assert [p[0] for p in parts] == ["study", expected]
    assert "[9]" not in parts[-1][1]
