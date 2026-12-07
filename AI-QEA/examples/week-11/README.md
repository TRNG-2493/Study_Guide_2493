# Week 11 examples

All scripts reuse ShopBot from [`../week-10/shopbot/`](../week-10/shopbot/) (via `shopbot_path.py`) and run offline with `--fake`.

| Folder | Files | Lesson |
|---|---|---|
| `responsible_ai/` | `variants.py` (demographic variants), `fairness_metrics.py` + synthetic `refund_decisions.csv` | W11 D1 |
| `regression/` | `compare_runs.py`: row-level diff of two `run_golden.py --out` reports | W11 D1–D2 |
| `ci/` | `.gitlab-ci.yml` (extends the W9 D4 pipeline), `gate.py`, `quality_gates.json`, `baseline_golden.json` | W11 D2 |
| `observability/` | `monitored_shopbot.py` (audit log), `dashboard.py`, `review_queue.py` | W11 D3 |

`ci/baseline_golden.json` was produced with the **fake** model. Regenerate it with your real model before trusting the gate:

```bash
cd examples/week-10/shopbot
python run_golden.py --repeat 3 --out ../../week-11/ci/baseline_golden.json --report-only
```

The CI YAML was parsed and its scripts run locally. It was not run on a GitLab runner. GitLab only reads `.gitlab-ci.yml` at the repository root.
