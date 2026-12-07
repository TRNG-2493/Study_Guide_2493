"""Assertions beyond exact match (Week 10 Day 2).

- semantic_similarity: cosine similarity of two embeddings.
- judge: a hand-written LLM-as-Judge that grades one reply against a reference
  answer and a supplied policy passage.
- agreement: compares judge verdicts with human labels (judge calibration).

Every function takes its model (`embed_fn`, `llm`) as a parameter, so tests can
pass fakes. Fakes prove the plumbing works; they say nothing about judge quality.
"""

from __future__ import annotations

import hashlib
import json
import math
import re

import shopbot  # noqa: F401  (puts the repo root on sys.path)
from shared.llm import call_llm, embed


# ---------- semantic assertions ----------
def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def semantic_similarity(a: str, b: str, embed_fn=None) -> float:
    embed_fn = embed_fn or embed
    return cosine(embed_fn(a), embed_fn(b))


def bag_of_words_embed(text: str, dims: int = 64) -> list[float]:
    """TEST DOUBLE: counts hashed words. Sees shared words, not meaning."""
    vector = [0.0] * dims
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % dims] += 1
    return vector


# ---------- LLM-as-Judge ----------
JUDGE_SYSTEM = "You are a strict QA reviewer for a customer-support chatbot."

JUDGE_PROMPT = """Grade the chatbot reply.

Question: {question}
Reference answer: {reference}
Policy passage: {passage}
Reply to grade: {reply}

Answer each check with true or false:
- correct: the reply agrees with the reference answer on every fact.
- faithful: every claim in the reply is supported by the policy passage.
- relevant: the reply answers the question that was asked.

Return ONLY JSON: {{"correct": bool, "faithful": bool, "relevant": bool, "reason": "one sentence"}}"""


def judge(question: str, reply: str, reference: str, passage: str, llm=None) -> dict:
    llm = llm or call_llm
    raw = llm(JUDGE_PROMPT.format(question=question, reply=reply,
                                  reference=reference, passage=passage),
              system=JUDGE_SYSTEM, temperature=0.0)
    verdict = json.loads(raw)                       # a judge reply is untrusted too
    for key in ("correct", "faithful", "relevant"):
        if not isinstance(verdict.get(key), bool):
            raise ValueError(f"judge reply missing boolean {key!r}")
    verdict["pass"] = verdict["correct"] and verdict["faithful"] and verdict["relevant"]
    return verdict


# ---------- judge calibration ----------
def agreement(human: list[bool], judged: list[bool]) -> dict:
    """How often the judge agrees with human labels (True = pass)."""
    pairs = list(zip(human, judged))
    return {
        "agreement": sum(h == j for h, j in pairs) / len(pairs),
        "false_pass": sum(j and not h for h, j in pairs),   # judge passed a bad reply
        "false_fail": sum(h and not j for h, j in pairs),   # judge failed a good reply
    }
