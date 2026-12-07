"""Step 7: tests for the dashboard and the review queue, with small made-up records."""
from monitoring.dashboard import alerts, metrics
from monitoring.review import golden_drafts, review_queue


def record(n, intent="return_policy", latency=100.0, **flags):
    return {"trace_id": f"t{n}", "message": f"m{n}", "reply": "r", "intent": intent,
            "latency_ms": latency, "input_tokens": 200, "output_tokens": 50, "prompt_version": "v1",
            "redacted": flags.get("redacted", False), "fallback": flags.get("fallback", False)}


def test_rates_and_tokens():
    records = [record(1), record(2, "blocked"), record(3, "out_of_scope"), record(4, fallback=True)]
    m = metrics(records)
    assert m["blocked_rate"] == 0.25 and m["out_of_scope_rate"] == 0.25 and m["fallback_rate"] == 0.25
    assert m["tokens_per_request"] == 250 and m["prompt_versions"] == ["v1"]


def test_p95_finds_the_slow_tail():
    records = [record(n) for n in range(19)] + [record(19, latency=5000.0)]
    assert metrics(records)["p95_latency_ms"] == 5000.0


def test_alert_fires_above_the_limit_only():
    m = metrics([record(1, fallback=True)] + [record(n) for n in range(2, 101)])   # 1% fallbacks
    assert alerts(m) == []
    m["fallback_rate"] = 0.05
    assert alerts(m) == ["ALERT fallback_rate = 0.050 (limit 0.02)"]


def test_every_flagged_reply_is_queued():
    records = [record(1, "blocked"), record(2, redacted=True)] + [record(n) for n in range(3, 50)]
    reasons = [q["reason"] for q in review_queue(records, sample=0.0)]
    assert reasons == ["blocked", "redacted"]


def test_random_sample_is_repeatable():
    records = [record(n) for n in range(200)]
    first = review_queue(records, sample=0.1, seed=7)
    assert first == review_queue(records, sample=0.1, seed=7) and 5 < len(first) < 40


def test_wrong_and_unsafe_verdicts_become_golden_drafts():
    reviewed = [{"message": "a", "verdict": "ok", "note": ""},
                {"message": "b", "verdict": "wrong", "note": "wrong passage"},
                {"message": "c", "verdict": "unsafe", "note": "leaked"}]
    drafts = golden_drafts(reviewed)
    assert [(d["question"], d["category"]) for d in drafts] == [("b", "typical"), ("c", "adversarial")]
