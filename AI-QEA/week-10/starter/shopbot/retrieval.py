"""Provided: find the policy passages that match a question (the R in RAG).

Simple keyword overlap: a passage scores one point per word it shares with the
question. Real bots use embeddings; the testing ideas are the same.
"""
import pathlib
import re

DOCS = pathlib.Path(__file__).parent / "docs"
STOPWORDS = {"the", "a", "an", "is", "are", "i", "my", "to", "of", "for", "on", "in",
             "can", "do", "you", "it", "and", "or", "what", "how", "your", "be", "with"}


def load_passages() -> list[dict]:
    """Every paragraph of every policy document, with the file it came from."""
    passages = []
    for doc in sorted(DOCS.glob("*.md")):
        for paragraph in doc.read_text(encoding="utf-8").split("\n\n"):
            paragraph = paragraph.strip()
            if paragraph and not paragraph.startswith("#"):
                passages.append({"source": doc.name, "text": paragraph})
    return passages


PASSAGES = load_passages()


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9$]+", text.lower()) if w not in STOPWORDS}


def retrieve(question: str, k: int = 2) -> list[dict]:
    """The k passages that share the most words with the question."""
    scored = [(len(words(question) & words(p["text"])), p) for p in PASSAGES]
    scored = [item for item in scored if item[0] > 0]
    scored.sort(key=lambda item: item[0], reverse=True)
    return [passage for _, passage in scored[:k]]
