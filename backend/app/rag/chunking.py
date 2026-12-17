import re
import unicodedata

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import settings as cfg
from app.rag.embeddings import model
from app.rag.safety import injection


def clean(text):
    text = unicodedata.normalize("NFKC", text)
    text = "".join(
        c for c in text if c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cf")
    )
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def split_pages(pages):
    tokenizer = model().tokenizer

    def length(text):
        return len(tokenizer.encode(text, add_special_tokens=False, verbose=False))

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=cfg.chunk_size,
        chunk_overlap=cfg.chunk_overlap,
        length_function=length,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    result = []
    for page, text in enumerate(pages, 1):
        if injection(text):
            raise ValueError("Unsafe text")
        for content in splitter.split_text(text):
            count = length(content)
            if count:
                result.append(
                    dict(
                        page_number=page,
                        content=content,
                        token_count=count,
                        chunk_index=len(result),
                    )
                )
            if len(result) > 10000:
                raise ValueError("Too many chunks")
    if not result:
        raise ValueError("No text")
    return result
