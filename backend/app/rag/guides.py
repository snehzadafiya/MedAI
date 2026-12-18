"""Source mapping for the bundled guide. User uploads never enter the authoring path."""

import hashlib
import json
import re
from pathlib import Path

from app.rag.safety import allowed, normalize

DATA = Path(__file__).resolve().parents[3] / "data"
GUIDE = DATA / "sample_documents/health-guide.pdf"
GUIDE_HASH = hashlib.sha256(GUIDE.read_bytes()).hexdigest()
manifest = (DATA / "guides.json").read_bytes()
PAGES = json.loads(manifest)
PAGE_TEXT = [item["question"] + " " + item["answer"] for item in PAGES]


def load_lessons(path):
    if not path.exists():
        return {}
    data = json.loads(path.read_bytes())
    if (
        data.get("source") != hashlib.sha256(manifest).hexdigest()
        or data.get("model") != "gemini-3.1-flash-lite"
    ):
        return {}
    return {
        page: text
        for page, text in enumerate(data["answers"], 1)
        if isinstance(text, str)
        and 35 <= len(text) <= 550
        and not re.search(r"[\n\r<>\[\]*#`]", text)
        and allowed(text + " [1]", 1)
    }


LESSONS = load_lessons(DATA / "lessons.json")


def provider_options(settings):
    models = settings.providers.copy()
    if LESSONS:
        models["education"] = "Gemini · study guides"
    models["extractive"] = "Source excerpts"
    default = (
        settings.llm_provider if settings.llm_provider in models else next(iter(models))
    )
    return {"models": models, "default": default}


def guide_text(pages):
    """Remove running heads and source footers after checking the extracted evidence."""
    if len(pages) != len(PAGES):
        raise ValueError("Guide length mismatch")
    for page, text, entry in zip(pages, PAGE_TEXT, PAGES, strict=True):
        if text not in " ".join(page.split()) or entry["url"] not in page:
            raise ValueError("Guide and source register differ")
    return PAGE_TEXT.copy()


def source_url(digest, page, default):
    if digest == GUIDE_HASH and 1 <= page <= len(PAGES):
        return PAGES[page - 1]["url"]
    return default


def lesson(hit, question, language):
    if language != "en" or hit.digest != GUIDE_HASH or hit.page not in LESSONS:
        return None
    entry = PAGES[hit.page - 1]
    if (
        normalize(question) == normalize(entry["question"])
        and hit.text == PAGE_TEXT[hit.page - 1]
    ):
        return LESSONS[hit.page] + " [1]"
    return None


def covers(query, score):
    # A condition name can dominate similarity even for a missing treatment topic.
    return score >= 0.50 and not re.search(
        r"\b(cures?|treat(?:ment|ments|ing)?|remed(?:y|ies)|medica(?:tion|tions)|drugs?|dos(?:e|age)|prevent(?:ion)?|prescriptions?|surgery|prognosis)\b",
        normalize(query),
    )
