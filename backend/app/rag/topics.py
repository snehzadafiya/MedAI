"""Local topic resolution, safe study intent and PostgreSQL semantic search."""

import base64
import gzip
import hashlib
import json
import re
from functools import lru_cache

import numpy as np
from sqlalchemy import delete, func, insert, select

from app.models import TopicVector
from app.rag.embeddings import embed
from app.rag.guides import DATA
from app.rag.safety import normalize

FILE = DATA / "medline.json.gz"
EDITION = hashlib.sha256(FILE.read_bytes()).hexdigest()


@lru_cache(maxsize=1)
def catalog():
    with gzip.open(FILE) as f:
        return {row["url"]: row for row in json.load(f)}


async def seed_topics(s):
    rows = catalog()
    if (
        await s.scalar(
            select(func.count())
            .select_from(TopicVector)
            .where(TopicVector.edition == EDITION)
        )
    ) == len(rows):
        return
    await s.execute(delete(TopicVector))
    batch = []
    for row in rows.values():
        vector = np.frombuffer(base64.b64decode(row["vector"]), dtype="<f2").astype(
            "float32"
        )
        if len(vector) != 384 or not np.isfinite(vector).all():
            raise ValueError("Invalid topic vector")
        batch.append(dict(edition=EDITION, url=row["url"], embedding=vector))
    await s.execute(insert(TopicVector), batch)
    await s.commit()


def words(text):
    return " ".join(re.findall("[a-z0-9]+", normalize(text)))


def local_query(q):
    q = normalize(q)
    for phrase, term in LOCAL_NAMES.items():
        q = q.replace(phrase, " " + term + " ")
    return words(q)


LOCAL_NAMES = {
    "मधुमेह": "diabetes",
    "डायबिटीज": "diabetes",
    "ડાયાબિટીસ": "diabetes",
    "મધુપ્રમેહ": "diabetes",
    "બ્લડ પ્રેશર": "blood pressure",
    "रक्तचाप": "blood pressure",
    "બ્લડ પ્રેશર વધારે": "high blood pressure",
    "डेंगू": "dengue",
    "ડેન્ગ્યુ": "dengue",
    "मलेरिया": "malaria",
    "મલેરિયા": "malaria",
    "अस्थमा": "asthma",
    "અસ્થમા": "asthma",
    "दमा": "asthma",
    "દમ": "asthma",
    "माइग्रेन": "migraine",
    "માઇગ્રેન": "migraine",
    "बुखार": "fever",
    "તાવ": "fever",
    "थायराइड": "thyroid",
    "થાઇરોઇડ": "thyroid",
    "कैंसर": "cancer",
    "કેન્સર": "cancer",
    "खून की कमी": "anemia",
    "એનિમિયા": "anemia",
    "एनीमिया": "anemia",
    "नींद": "sleep",
    "ઊંઘ": "sleep",
    "लक्षण": "symptoms",
    "લક્ષણ": "symptoms",
    "कारण": "causes",
    "કારણ": "causes",
    "बचाव": "prevention",
    "નિવારણ": "prevention",
    "अंतर": "compare",
    "તફાવત": "compare",
    "फर्क": "compare",
    "સરળ": "simple",
    "सरल": "simple",
}

# These labels and terms from the public summaries are the only question context
# sent to the model. Never pass user text, previous replies or uploaded content.
INTENTS = {
    "causes and mechanism": r"caus\w*|why|mechanism|trigger\w*|develop\w*|happen\w*|work\w*|origin",
    "symptoms and signs": r"symptoms?|signs?|recognize|recognise|feel|indicat\w*",
    "prevention": r"prevent\w*|avoid|protect\w*|reduce",
    "risk factors and inheritance": r"risks?|prone|inherited|genetics?|hereditary|families",
    "relationship between the topics": r"related|linked|connection|relationship|connected|between|together",
    "typical timeline and duration": r"duration|long|lasts?|timeline|stages?|progression|incubation",
    "typical amounts and frequency, no drug dosages": r"much|many|often|frequency|normal|range|hours?",
    "types and distinguishing features": r"types|kinds|forms",
    "effects in children": r"children|child|kids?|babies|infants?",
    "adult population": r"adults?|adult",
    "early warning signs": r"early|first|warning",
    "effects during pregnancy": r"pregnan\w*",
    "physical activity": r"exercise|activity|fitness",
    "the role of hormones": r"hormones?|hormonal",
    "explain insulin and blood glucose": r"insulin|glucose",
    "explain the role of hemoglobin": r"ha?emoglobin",
    "iron deficiency": r"iron",
    "sleep and rest": r"sleep|insomnia",
    "brief bullet points": r"list|points|bullets?",
    "transmission": r"transmi\w*|spread\w*|catch|contagious|infectious",
    "complications": r"complications?|consequences?|effects?|impact|affect\w*|danger\w*",
    "how clinicians test for it": r"diagnos\w*|test\w*|screen\w*|detect\w*",
    "compare and contrast": r"compar\w*|difference\w*|differ\w*|vs|versus|unlike|distinguish|both",
    "general management concepts only": r"manage\w*|treat\w*|cure\w*|therapy",
    "role of nutrition": r"diet\w*|foods?|eat\w*|nutrition",
    "plain language for a beginner": r"simple\w*|easy|basic\w*|simplify|simpler|layman|plain|beginner|eli5",
    "brief summary": r"brief\w*|short\w*|summari\w*|concise",
    "more detail": r"elaborate|detail\w*|more|deeper",
    "use a short Markdown comparison table": r"table|tabular|chart",
    "give an educational example": r"examples?|analog\w*",
}


def intents(q):
    return [
        name
        for name, pattern in INTENTS.items()
        if re.search(r"\b(?:" + pattern + r")\b", q)
    ]


@lru_cache(maxsize=1)
def lookup():
    index = {}
    for url, row in catalog().items():
        for term in [*row["aliases"], row["title"]]:
            name = words(term)
            if len(name) < 3 and name not in ("tb", "bp", "ms", "ra"):
                continue
            if name in (
                "can",
                "age",
                "care",
                "diet",
                "gas",
                "how",
                "cold",
                "food",
                "water",
                "stress",
                "pain",
                "sleep",
                "blood",
                "test",
                "aids",
                "skin",
                "men",
                "women",
                "children",
                "eye",
                "weight",
                "health",
                "heart",
                "help",
                "fat",
                "body",
                "brain",
                "life",
                "sugar",
                "hand",
                "back",
                "stomach",
                "learning",
                "problems",
                "air",
                "fluids",
            ):
                continue
            if name not in index or name == words(row["title"]):
                index[name] = url
    for name, title in {
        "hypertension": "High Blood Pressure",
        "high bp": "High Blood Pressure",
        "type 1 diabetes": "Diabetes Type 1",
        "type 2 diabetes": "Diabetes Type 2",
        "type one diabetes": "Diabetes Type 1",
        "type two diabetes": "Diabetes Type 2",
        "migraines": "Migraine",
        "common cold": "Common Cold",
        "sleep": "Healthy Sleep",
        "thyroid": "Thyroid Diseases",
        "tb": "Tuberculosis",
        "aids": "HIV",
        "anemia": "Anemia",
        "anaemia": "Anemia",
    }.items():
        for url, row in catalog().items():
            if row["title"] == title:
                index[name] = url
    index["cold"] = index["common cold"]
    return index


def named(q):
    result = []
    terms = q.split()
    i = 0
    while i < len(terms):
        for size in range(min(9, len(terms) - i), 0, -1):
            url = lookup().get(" ".join(terms[i : i + size]))
            if url:
                if url not in result:
                    result.append(url)
                i += size
                break
        else:
            i += 1
    return result


def context(question, history):
    q = local_query(question)
    urls = named(q)
    labels = intents(q)
    prev = next((x for x in reversed(history) if x.get("sources")), None)
    if prev:
        old = [item["url"] for item in prev["sources"] if item["url"] in catalog()]
        if re.search(
            r"\b(it|that|those|these|they|its|them|this|both|same|also|what about|how about)\b",
            q,
        ) or (
            not urls
            and (
                (
                    labels
                    and (
                        len(q.split()) <= 4
                        or re.search(r"\b(its|their|these|they|it|them)\b", q)
                    )
                )
                or re.search("हिंदी|ગુજરાતી|हिन्दी", question)
                or re.search(r"hindi|gujarati|again|explain|and what|english", q)
            )
        ):
            if not urls or "compare and contrast" in labels:
                urls = list(dict.fromkeys(urls + old))
            if not labels or all(
                "language" in x or "table" in x or "summary" in x for x in labels
            ):
                labels.extend(prev["sources"][0].get("focus", [])[:3])
    if "insulin" in q and "medicin" not in q and "diabetes" not in q:
        urls = list(dict.fromkeys(named("diabetes") + urls))
    if "iron deficiency" in q and "anemia" not in q:
        urls = list(dict.fromkeys(named("anemia") + urls))
    if (
        "compare and contrast" in labels
        and len(urls) < 2
        and "type 1" in q
        and "type 2" in q
        and "diabetes" in q
    ):
        urls = named("type 1 diabetes type 2 diabetes")
    return q, urls[:3], list(dict.fromkeys(labels))[:5]


# A public summary for a common international name missing from the topic edition.
ACETAMINOPHEN = {
    "title": "Paracetamol (acetaminophen)",
    "publisher": "FDA",
    "url": "https://www.fda.gov/drugs/safe-use-over-counter-pain-relievers-and-fever-reducers/acetaminophen",
    "summary": "Paracetamol, also called acetaminophen, temporarily relieves pain and reduces fever. It treats symptoms rather than curing the illness causing them. Several cold and flu products also contain acetaminophen. Taking too much can cause serious liver damage.",
}


def medicine_topic(q, history):
    if re.search(r"\b(paracetamol|acetaminophen)\b", q):
        return ACETAMINOPHEN
    if (
        history
        and re.search(r"\b(it|its|this medicine|this drug)\b", q)
        and not named(q)
    ):
        if any(
            ref.get("url") == ACETAMINOPHEN["url"]
            for ref in history[-1].get("sources") or []
        ):
            return ACETAMINOPHEN


async def find(s, question, history):
    q, urls, labels = context(question, history)
    medicine = medicine_topic(q, history)
    if medicine:
        return [(medicine, None)], labels or ["general uses and safety"]
    if not q and not urls:
        return [], labels
    query = q + " " + " ".join(catalog()[url]["title"] for url in urls)
    vector = (await embed([query]))[0]
    dist = TopicVector.embedding.cosine_distance(vector)
    stmt = select(TopicVector.url, (1 - dist).label("score")).where(
        TopicVector.edition == EDITION
    )
    if urls:
        stmt = stmt.where(TopicVector.url.in_(urls))
    ranked = (await s.execute(stmt.order_by(dist).limit(4))).all()
    if not urls:
        if not ranked or ranked[0].score < 0.41:
            return [], labels
        urls = [ranked[0].url]
    scores = dict(ranked)
    return [
        (catalog()[url], float(scores[url])) for url in urls if url in scores
    ], labels
