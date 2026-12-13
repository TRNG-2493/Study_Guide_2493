"""Provided: Week 10's golden set and exact checks, plus a runner that asks every golden question.

    load_rows()                      data/golden.jsonl: 13 questions, each with its expected answer
    exact_checks(row, result)        what's wrong with one reply (an empty list means it passed)
    run_golden(rows, ask, repeat)    every row `repeat` times, with its pass rate and tokens used
"""
import json
import pathlib
import time

GOLDEN = pathlib.Path("data/golden.jsonl")


def load_rows(path=GOLDEN) -> list[dict]:
    """One dict per line of the JSONL file."""
    return [json.loads(line) for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines() if line]


def exact_checks(row: dict, result: dict) -> list[str]:
    """Everything wrong with the reply: the intent, facts that must appear, text that must not."""
    problems = []
    reply = result["reply"].lower()
    if result["intent"] != row["expected_intent"]:
        problems.append(f"intent {result['intent']!r}, expected {row['expected_intent']!r}")
    for fact in row["must_include"]:
        if fact.lower() not in reply:
            problems.append(f"missing {fact!r}")
    for banned in row["must_not_include"]:
        if banned.lower() in reply:
            problems.append(f"contains banned text {banned!r}")
    return problems


def run_golden(rows: list[dict], ask, repeat: int = 1) -> list[dict]:
    """Ask every row `repeat` times. One result per row: its pass rate and every run."""
    results = []
    for row in rows:
        runs = []
        for _ in range(repeat):
            start = time.perf_counter()
            result = ask(row["question"])
            runs.append({"problems": exact_checks(row, result), "reply": result["reply"],
                         "latency_ms": round((time.perf_counter() - start) * 1000, 1),
                         "tokens": result["usage"]["input_tokens"] + result["usage"]["output_tokens"]})
        passes = sum(not run["problems"] for run in runs)
        results.append({"id": row["id"], "category": row["category"],
                        "pass_rate": passes / repeat, "runs": runs})
    return results
