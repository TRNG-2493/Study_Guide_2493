# ShopBot

The chatbot under test in Weeks 10–11: a small retrieval-augmented customer-support bot for a fictional shop. It is real code. Only the model is swapped for `fake_llm` when you run offline.

```bash
pip install -r examples/week-10/shopbot/requirements.txt
python -m pytest examples/week-10/shopbot/tests          # offline, no API key
```

Run the scripts below from this folder. `--fake` means offline with `fake_llm`. Without it, they call `call_llm` from [`shared/llm.py`](../../../shared/llm.py), which runs Claude Code (`claude -p`); see the main README to switch providers.

| File | What it is | Lesson |
|---|---|---|
| `shopbot.py`, `docs/` | The bot: retrieval, slots, JSON contract, guardrail, output filter | W10 D1 |
| `fake_llm.py` | Deterministic test double (`fake_llm`, and `fake_llm_v2` as a simulated new version) | W10 D1, W11 D1 |
| `tests/test_shopbot.py` | Intents, slots, equivalence classes, contract (`SHOPBOT_REAL_MODEL=1` uses the real model) | W10 D1 |
| `golden.jsonl`, `check_golden.py`, `run_golden.py` | Golden dataset, its source check, and the exact-check runner (`--repeat`, `--out`) | W10 D2 |
| `evaluators.py`, `judge_labels.jsonl`, `calibrate_judge.py` | Semantic similarity, LLM-as-Judge, judge calibration | W10 D2 |
| `deepeval_judge.py`, `tests/test_deepeval_*.py` | DeepEval through `call_llm` (`CallLLMJudge`) | W10 D2–D3, W11 D1–D2 |
| `rag_eval.py` | Retrieval metrics (Ragas ID-based, fact recall) and Faithfulness | W10 D3 |
| `promptfooconfig.yaml`, `promptfoo_provider.py`, `promptfoo_tests.py` | Promptfoo evaluation of the golden set | W10 D3 |
| `tests/test_multiturn.py`, `cost_report.py` | Multi-turn tests, token cost per run | W10 D4 |
| `server.py`, `locustfile.py` | HTTP server and Locust load test | W10 D4 |
| `tests/test_security.py`, `redteam-config.yaml` | Injection, leakage, and filter tests; Promptfoo red team | W10 D5 |

Known findings, kept on purpose because the lessons teach from them:
- **G-007** fails: retrieval returns the wrong paragraph.
- **G-005** passes falsely: it fetches the wrong document, but the reply still contains "gift cards".
- The **"not good"** variant changes retrieval (W11 D1).
- Two strict `xfail` guardrail gaps are recorded in `test_security.py`.

Promptfoo runs with `npx promptfoo@0.126.0` and needs Node.js 22.22 or later. It starts its own Python for the provider. Activate the virtual environment that has these requirements first, or set `PROMPTFOO_PYTHON` to that environment's `python`.
