"""Provided: a small load test in plain Python. Many simulated customers chat with the server at once."""
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from evals.cost import percentile

CONVERSATION = ["How long do I have to return something?", "Do you ship to Canada?", "Where is order 12345?"]


def post_chat(url: str, message: str, history: list[dict]) -> dict:
    request = urllib.request.Request(url, data=json.dumps({"message": message, "history": history}).encode(),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())


def one_customer(url: str) -> list[tuple[float, str | None]]:
    """One three-turn conversation: (latency in ms, error or None) per message."""
    history, results = [], []
    for message in CONVERSATION:
        start = time.perf_counter()
        try:
            reply = post_chat(url, message, history)
            error = None if reply.get("reply") else "empty reply"
        except OSError as err:                        # refused, reset, timed out, HTTP error
            reply, error = {}, type(err).__name__
        results.append(((time.perf_counter() - start) * 1000, error))
        if error:
            break
        history += [{"role": "user", "content": message}, {"role": "assistant", "content": reply["reply"]}]
    return results


def load_test(url: str, users: int, conversations: int) -> dict:
    """`conversations` conversations, at most `users` at the same time. Percentiles, not averages."""
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=users) as pool:
        results = [r for batch in pool.map(one_customer, [url] * conversations) for r in batch]
    seconds = time.perf_counter() - start
    latencies = [ms for ms, error in results if error is None]
    return {"requests": len(results), "failures": sum(error is not None for _, error in results),
            "p50_ms": percentile(latencies, 50) if latencies else None,
            "p95_ms": percentile(latencies, 95) if latencies else None,
            "requests_per_s": len(results) / seconds}
