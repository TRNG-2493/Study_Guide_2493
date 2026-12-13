"""Step 5: tests for the cost and load code. The load test runs against a real local server."""
import threading

from evals.cost import cost_report, percentile
from evals.load import load_test
from shared.fake_llm import fake_llm
from shopbot.server import make_server


def test_one_slow_request_decides_p95():
    latencies = [10, 20, 30, 40, 50, 60, 70, 80, 90, 1000]
    assert percentile(latencies, 50) == 50
    assert percentile(latencies, 95) == 1000          # the average (145) would hide it


def test_cost_uses_the_price_per_million_tokens():
    def fixed_usage(question):
        return {"usage": {"input_tokens": 250_000, "output_tokens": 50_000}}

    rows = [{"id": "A", "question": "q"}, {"id": "B", "question": "q"}]
    report = cost_report(rows, fixed_usage, input_price=3.00, output_price=15.00)
    assert (report["input_tokens"], report["output_tokens"]) == (500_000, 100_000)
    assert round(report["cost_usd"], 2) == 3.00       # 0.5 million x $3 + 0.1 million x $15


def test_load_test_counts_requests_and_failures():
    server = make_server(fake_llm, port=0)            # port 0: any free port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/chat"
        stats = load_test(url, users=5, conversations=10)
        assert (stats["requests"], stats["failures"]) == (30, 0)
        assert load_test(url.replace("/chat", "/nope"), users=1, conversations=1)["failures"] == 1
    finally:
        server.shutdown()
