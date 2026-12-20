"""Compile the MedlinePlus public-domain English health topic summaries for private RAG."""

import base64
import gzip
import hashlib
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.rag.compact import MiniLM


def clean(source):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", source)).split())


def build(xml, model):
    rows = []
    for topic in ET.parse(xml).getroot():
        url = topic.get("url")
        if topic.get("language") != "English" or not re.fullmatch(
            r"https://medlineplus\.gov/[a-z0-9-]+\.html", url
        ):
            continue
        summary = clean(topic.findtext("full-summary") or "")
        if len(summary) < 90:
            continue
        title = topic.get("title")
        aliases = [
            clean(x.text)
            for x in topic
            if x.tag in ("also-called", "see-reference") and x.text
        ]
        rows.append(dict(title=title, url=url, summary=summary, aliases=aliases))
    vectors = model.encode(
        [
            ". ".join([row["title"]] * 2 + row["aliases"][:6] + [row["summary"][:320]])
            for row in rows
        ]
    )
    for row, vector in zip(rows, vectors, strict=True):
        row["vector"] = base64.b64encode(vector.astype("<f2").tobytes()).decode()
    target = ROOT / "data/medline.json.gz"
    target.write_bytes(
        gzip.compress(json.dumps(rows, ensure_ascii=False).encode(), mtime=0)
    )
    print(
        len(rows),
        "summaries",
        target.stat().st_size,
        "bytes",
        hashlib.sha256(target.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]), MiniLM(Path(sys.argv[2]), 2, 384))
