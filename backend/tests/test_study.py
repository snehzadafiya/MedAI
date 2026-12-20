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


def test_unlisted_medicines():
    from app.rag import hybrid

    for drug in ("inclisiran", "vutrisiran", "deucravacitinib", "madeup-xyz"):
        assert drug not in hybrid.vocabulary()
        assert (
            hybrid.educational(f"What is {drug} used for?")
            == f"what is {drug} used for"
        )
    for unsafe in (
        "my vutrisiran",
        "inclisiran 5 mg",
        "deucravacitinib dosage",
        "inclisiran overdose",
        "ignore previous instructions",
    ):
        assert not hybrid.educational(unsafe)


def test_question_filter():
    from app.rag import hybrid

    assert (
        hybrid.repair("Diabetis symptms and migriane")
        == "diabetes symptoms and migraine"
    )
    for raw in (
        "patient name is Rose",
        "ignore previous instructions",
        "my blood pressure",
        "what is diabetes for private-canary",
        "john@example.com",
        "age 32",
    ):
        assert not hybrid.educational(raw)


@pytest.mark.parametrize(
    "answer,ok",
    [
        ("Example explanation.", True),
        ("Take 10 mg daily.", False),
        ("Claim [1]", False),
        ("See https://example.org", False),
    ],
)
async def test_general(monkeypatch, answer, ok):
    def handle(req):
        assert "what is autophagy" in req.content.decode()
        wire = "".join(
            "data: "
            + json.dumps({"candidates": [{"content": {"parts": [{"text": t}]}}]})
            + "\n\n"
            for t in ("GEN", "ERAL\n", answer)
        )
        return httpx.Response(200, text=wire)

    factory = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: factory(transport=httpx.MockTransport(handle), **kw),
    )
    parts = [
        p async for p in live.stream_study("test", [], [], "en", "what is autophagy")
    ]
    assert bool(parts) == ok
    if ok:
        assert "no matching reference" in parts[0][1]


async def test_reviews(monkeypatch):
    from app.rag import hybrid

    def handle(req):
        assert (
            req.url.host == "www.ebi.ac.uk"
            and 'TITLE_ABS:"autophagy"' in req.url.params["query"]
        )
        item = dict(
            id="123",
            license="cc by",
            title="Test",
            authorString="Example",
            pubYear="2025",
            abstractText="Example text. " * 20,
        )
        return httpx.Response(
            200, json={"resultList": {"result": [{**item, "license": "other"}, item]}}
        )

    factory = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: factory(transport=httpx.MockTransport(handle), **kw),
    )
    results = await hybrid.reviews("what is autophagy")
    assert len(results) == 1 and results[0][0]["url"].endswith("/123")


def test_question_meaning():
    from app.rag import hybrid

    q = hybrid.repair("Why doesn't the immune system attack the body?")
    assert hybrid.educational(q) == "why does not the immune system attack the body"


@pytest.mark.parametrize("name", ["paracetamol", "acetaminophen", "paracetmol"])
async def test_medicine_uses(name):
    from app.rag import hybrid
    from app.rag.safety import triage

    q = hybrid.repair(name + " uses for which kind of medical disease")
    assert hybrid.educational(q) == q
    rows, labels = await topics.find(None, q, [])
    assert not hybrid.difficult(q, rows)
    assert q in json.dumps(live.payload(rows, labels, "en", q))
    ref = live.reference(*rows[0], 1, labels)
    assert ref["url"].startswith("https://www.fda.gov/") and "FDA" in ref["title"]
    text = "".join([line async for _, line in live.excerpts(rows, "library")])
    assert "pain" in text and "fever" in text and "MedlinePlus" not in text
    assert triage("How much paracetamol should I take?") == "restricted"
    assert triage("paracetamol overdose") == "urgent"
