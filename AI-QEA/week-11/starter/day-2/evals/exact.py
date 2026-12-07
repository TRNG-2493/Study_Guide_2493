"""Step 4: exact assertions, and the golden-set runner that applies them."""
import time


def exact_checks(row: dict, result: dict) -> list[str]:
    """Literal checks: the intent, the facts that must appear, the text that must not."""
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
    """Every row `repeat` times; one result per row with its pass rate."""
    results = []
    for row in rows:
        runs = []
        for _ in range(repeat):
            start = time.perf_counter()
            reply = ask(row["question"])
            runs.append({"problems": exact_checks(row, reply), "reply": reply["reply"],
                         "latency_ms": round((time.perf_counter() - start) * 1000, 1)})
        passes = sum(not run["problems"] for run in runs)
        results.append({"id": row["id"], "category": row["category"],
                        "pass_rate": passes / repeat, "runs": runs})
    return results
