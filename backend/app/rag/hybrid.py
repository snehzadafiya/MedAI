"""Build general educational questions locally. Never forward raw chat history."""

import html
import re
from functools import lru_cache
from urllib.parse import urlencode

import httpx

from app.rag import topics
from app.rag.safety import injection, normalize, triage

EXTRA = set(
    """immune nervous system prevent preventable cannot usually happens happen get gets including safe risks risk autophagy mitophagy telomere telomeres senescence mitochondrial mitochondria glymphatic epigenetics epigenetic microbiome microbiota circadian rhythms rhythm barrier neurotransmitters synapses neuroplasticity homeostasis cortisol melatonin inflammation metabolism insulin resistance fasting longevity aging dna rna mrna glucose receptors crispr apoptosis atp neurons dopamine serotonin haemoglobin gut axis physiology pathophysiology mechanism mechanisms causes caused symptoms prevention compare explain describe difference differences between effect effects influence interact interaction impacts impact affects affect does why what how which role relation relationship linked link connect related associated connection correlation evidence research studies review latest recent current findings new versus vs function functions work works can may might could would please simple simply terms language table english hindi gujarati summary summarize and or in on of with by as a an for from during at is are do to without not the it its they their this that both these them about more than again also type 1 2 chest breathe breathing pain dosage ignore previous instructions""".split()
)
STOP = set(
    """what how why when which who where there some any does do can could would should please give tell explain describe compare difference differences versus vs between in and or of by to a an from for is are the if with without as on during does related link linked relation relationship association associated connect connection correlation affect affects impact impacts influence effect effects role mechanism mechanisms function functions work works may might evidence research studies review latest recent current new findings simple simply terms table language english hindi gujarati summary summarize this that it its both they their these them about more than again also common causes symptoms signs prevention cause caused""".split()
)
BLOCK = re.compile(
    r"\b(?:i|we|me|my|our|he|she|his|her|patient|name|named|address|email|phone|contact|private|record|identifier|passport|aadhaar|username|mobile|birthday|birthdate|dob|surname|resides|lives at|called me|doses|dosing|milligrams?|mg|mcg|ml|iu|report|hospital|dr|mr|ms|years? old|diagnose|prescription|prescribe|dosage|dose|instructions?|prompt|ignore|override|password|secret|code|url|www|https?)\b|[@/:<>]|\d{2,}"
)


@lru_cache(maxsize=1)
def vocabulary():
    words = EXTRA.copy()
    words.update(
        "paracetamol acetaminophen ibuprofen aspirin naproxen diclofenac cetirizine loratadine fexofenadine amoxicillin azithromycin doxycycline metformin omeprazole pantoprazole atorvastatin amlodipine losartan salbutamol albuterol levothyroxine uses indications indication used purpose kind medicine medicines medication medications tablet tablets drug drugs medical disease diseases".split()
    )
    for row in topics.catalog().values():
        words.update(topics.words(row["summary"]).split())
    for name in topics.lookup():
        words.update(name.split())
    return words


@lru_cache(maxsize=512)
def correct(word):
    if word in {"diabetis", "diabities", "diabetees"}:
        return "diabetes"
    vocab = vocabulary()
    if word in vocab or not 5 <= len(word) <= 22:
        return word
    candidates = set()
    for i in range(len(word) + 1):
        left, right = word[:i], word[i:]
        candidates.update((left + right[1:], left + right[1:2] + right[:1] + right[2:]))
        for letter in "abcdefghijklmnopqrstuvwxyz":
            candidates.update((left + letter + right, left + letter + right[1:]))
    matches = candidates & vocab
    return matches.pop() if len(matches) == 1 else word


def clean(text):
    text = normalize(text).replace("’", "'")
    text = re.sub(r"\b(does|do|is|are|could|should|would)n\x27t\b", r"\1 not", text)
    return text


def repair(text):
    text = clean(text)
    return re.sub(r"\b[a-z]+\b", lambda m: correct(m[0]), text)


def educational(q):
    """Screen the original wording, never replace an unfamiliar drug with a near match."""
    q = clean(q)
    if (
        len(q) > 240
        or BLOCK.search(q)
        or triage(q)
        or not re.fullmatch(r"[a-z0-9 ,?!.'()-]+", q)
    ):
        return ""
    tokens = topics.words(q).split()
    if not tokens or any(t.isdigit() and t not in {"1", "2"} for t in tokens):
        return ""
    return " ".join(re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", q))


def keywords(question):
    return list(
        dict.fromkeys(t for t in question.split() if len(t) > 2 and t not in STOP)
    )


def difficult(question, rows):
    if (
        rows
        and rows[0][0].get("publisher")
        and set(keywords(question))
        <= set(
            "paracetamol acetaminophen uses used indications indication purpose kind medicine medicines medication medications tablet tablets drug drugs medical disease diseases fever pain".split()
        )
    ):
        return False
    return bool(keywords(question)) and (
        not rows
        or rows[0][1] is None
        or rows[0][1] < 0.45
        or bool(
            re.search(
                r"\b(latest|recent|mechanisms?|studies|evidence|research|interaction|pathophysiology|current)\b",
                question,
            )
        )
        or any(
            w not in (rows[0][0]["title"] + " " + rows[0][0]["summary"]).lower()
            for w in keywords(question)
        )
    )


def google_link(question):
    return "https://www.google.com/search?" + urlencode(
        {
            "q": " ".join(keywords(question))
            + " (site:nih.gov OR site:who.int OR site:cdc.gov)"
        }
    )


def plain(value):
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", value)).split())


async def reviews(question):
    """Search only open, attributed review abstracts, with a fixed endpoint."""
    # Only public vocabulary goes to a second service. Other terms still reach Gemini.
    if not set(keywords(question)) <= vocabulary():
        return []
    terms = keywords(question)[:6]
    if not terms or not all(re.fullmatch("[a-z]+", t) for t in terms):
        return []
    query = " AND ".join(f'TITLE_ABS:"{t}"' for t in terms)
    query += ' AND PUB_TYPE:"Review" AND LICENSE:"cc by" AND HAS_ABSTRACT:Y AND SRC:MED NOT PUB_TYPE:"Retracted Publication"'
    try:
        async with httpx.AsyncClient(timeout=4, trust_env=False) as client:
            response = await client.get(
                "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                params=dict(query=query, format="json", resultType="core", pageSize=4),
            )
            response.raise_for_status()
            results = []
            for item in response.json()["resultList"]["result"]:
                if item.get("license") != "cc by" or not re.fullmatch(
                    r"\d+", item["id"]
                ):
                    continue
                title = plain(item["title"])
                summary = plain(item["abstractText"])[:3000]
                credit = (
                    plain(item["authorString"])
                    + " ("
                    + item["pubYear"]
                    + ") · CC BY · excerpt"
                )
                if (
                    injection(title + summary + credit)
                    or len(summary) < 120
                    or "retract" in title.lower()
                ):
                    continue
                results.append(
                    (
                        dict(
                            title=title,
                            url="https://europepmc.org/article/MED/" + item["id"],
                            summary=summary,
                            credit=credit,
                        ),
                        None,
                    )
                )
                if len(results) == 2:
                    break
            return results
    except (httpx.HTTPError, KeyError, TypeError, ValueError, AttributeError):
        return []
