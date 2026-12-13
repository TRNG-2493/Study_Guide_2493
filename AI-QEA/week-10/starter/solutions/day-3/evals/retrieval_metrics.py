"""Step 3: score ShopBot's retrieval on its own, with no model: did the right text come back?"""
from shopbot.retrieval import retrieve


def doc_recall(retrieved: list[str], expected: list[str]) -> float:
    """Of the documents needed, how many were retrieved?"""
    return sum(doc in retrieved for doc in expected) / len(expected)


def doc_precision(retrieved: list[str], expected: list[str]) -> float:
    """Of the passages retrieved, how many came from a needed document?"""
    return sum(doc in expected for doc in retrieved) / len(retrieved) if retrieved else 0.0


def fact_recall(passages: list[dict], facts: list[str]) -> float | None:
    """Of the facts the answer needs, how many appear in the retrieved text? None if there are none."""
    if not facts:
        return None
    text = " ".join(p["text"].lower() for p in passages)
    return sum(fact.lower() in text for fact in facts) / len(facts)


def retrieval_scores(row: dict) -> dict:
    """All three metrics for one golden row, plus which documents came back."""
    passages = retrieve(row["question"])
    sources = [p["source"] for p in passages]
    return {"retrieved": sources,
            "doc_recall": doc_recall(sources, [row["source_doc"]]),
            "doc_precision": doc_precision(sources, [row["source_doc"]]),
            "fact_recall": fact_recall(passages, row["must_include"])}
