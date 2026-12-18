"""Prepare fixed education drafts for review. Never reads the chat database."""

import hashlib
import json
import sys
from pathlib import Path

import httpx
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
MODEL = "gemini-3.1-flash-lite"
GUIDES = ROOT / "data/guides.json"
OUTPUT = ROOT / "lessons.draft.json"


def prepare(client, key):
    raw = GUIDES.read_bytes()
    entries = json.loads(raw)
    sources = [{"question": e["question"], "source": e["answer"]} for e in entries]
    instructions = (
        "Edit a general adult educational glossary. Return a JSON array of plain text "
        "answers, one per entry in order. Use only the corresponding source. "
        "Write two short sentences in plain English. Keep qualifications and urgency. "
        "Do not add facts, diagnose, recommend treatment, use second person, ask "
        "questions or include citations, links, numbering or Markdown."
    )
    response = client.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        headers={"x-goog-api-key": key},
        json={
            "systemInstruction": {"parts": [{"text": instructions}]},
            "contents": [{"role": "user", "parts": [{"text": json.dumps(sources)}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": {"type": "ARRAY", "items": {"type": "STRING"}},
                "maxOutputTokens": 6000,
            },
        },
    )
    if response.status_code != 200:
        raise SystemExit(
            f"Gemini returned HTTP {response.status_code}. No drafts published."
        )
    parts = response.json()["candidates"][0]["content"]["parts"]
    answers = json.loads("".join(p["text"] for p in parts if not p.get("thought")))
    if len(answers) != len(entries) or not all(
        isinstance(s, str) and 35 <= len(s) <= 550 for s in answers
    ):
        raise ValueError("Check response format")
    return {
        "model": MODEL,
        "source": hashlib.sha256(raw).hexdigest(),
        "answers": answers,
    }


if __name__ == "__main__":
    if sys.argv[1:] != ["--unbilled-project"]:
        sys.exit(
            "Verify that the key belongs to a project without billing, then use --unbilled-project."
        )
    key = dotenv_values(ROOT / ".env", interpolate=False).get("GOOGLE_API_KEY")
    if not key:
        sys.exit("Missing GOOGLE_API_KEY")
    try:
        with httpx.Client(timeout=65, trust_env=False) as client:
            result = prepare(client, key)
    except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError):
        sys.exit("Could not generate complete lessons. No drafts published.")
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("Review each draft against its source before adding to data/lessons.json.")
