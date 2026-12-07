"""Step 5: semantic assertions. Compare meaning with embeddings, and pick the threshold from data."""
import hashlib
import math
import re


def cosine(a: list[float], b: list[float]) -> float:
    """1.0 = same direction (same meaning); 0.0 = nothing in common."""
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def bag_of_words_embed(text: str, dims: int = 64) -> list[float]:
    """TEST DOUBLE for an embedding model: counts words. Sees shared words, not meaning."""
    vector = [0.0] * dims
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % dims] += 1
    return vector


def semantic_similarity(a: str, b: str, embed_fn=bag_of_words_embed) -> float:
    return cosine(embed_fn(a), embed_fn(b))


def best_threshold(good: list[float], bad: list[float]) -> tuple[float, int]:
    """The threshold that best separates scores people marked good from bad, and how many it gets wrong."""
    candidates = sorted(set(good + bad))
    errors = lambda t: sum(s < t for s in good) + sum(s >= t for s in bad)   # noqa: E731
    best = min(candidates, key=errors)
    return best, errors(best)
