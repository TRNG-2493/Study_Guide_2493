"""Step 7: unit tests for the cost and load code. The load test runs against a real local server."""
import threading

from evals.cost import cost_report, percentile
from evals.load import load_test
from shared.fake_llm import fake_llm
from tools.server import make_server


def test_percentiles_use_the_nearest_rank():
    latencies = [10, 20, 30, 40, 50, 60, 70, 80, 90, 1000]
    assert percentile(latencies, 50) == 50
    assert percentile(latencies, 95) == 1000          # one slow request decides p95: averages hide it


def test_cost_uses_the_price_per_million_tokens():
    fixed = lambda question: {"usage": {"input_tokens": 250_000, "output_tokens": 50_000}}   # noqa: E731
    report = cost_report([{"id": "A", "question": "q"}, {"id": "B", "question": "q"}], fixed,
                         input_price=3.00, output_price=15.00)
    assert (report["input_tokens"], report["output_tokens"]) == (500_000, 100_000)
    assert round(report["cost_usd"], 2) == 3.00       # 0.5 M x $3 + 0.1 M x $15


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
