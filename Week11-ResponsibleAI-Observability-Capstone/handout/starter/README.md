# Week 11 handouts: starter files

The week's running example is **ShopHelp**, in **one folder per day**: `1-monday/` to `3-wednesday/`, plus an optional `4-live-lab/` for the Live Model Lab. Each folder holds two kinds of file: **ShopHelp, its stand-in models and their data**, which you test, and the **tools and saved results** that the pipeline and monitoring lectures need.

| Group | Files | You use them to |
|---|---|---|
| Policy and fixed replies | `store_policy.md`, `messages.py` | Know what the right answer is |
| Monday: responsible-AI data | `style_variants.jsonl`, `goodwill_v1.csv`, `variants/`, `toxicity_labels.jsonl`, `hostile_inputs.jsonl`, `harm_cases.jsonl`, `generated/` | Feed the bias, toxicity and harm tests |
| Monday: stand-in models | `rai_models.py` | Test a fair model and models with planted defects |
| Tuesday: the app and its pipeline | `config.json`, `prompts/`, `app.py`, `call_model.py`, `provider.py`, `ci_models.py`, `suites.py`, `record_all.py`, `env_run.py` | Run ShopHelp in replay, record or live mode, as a pipeline does |
| Tuesday: suites, results and rules | `golden/`, `attacks/`, `recordings/`, `baseline/`, `quality-gates.yml`, `waivers.yml`, `samples/leaky/` | Feed the pipeline jobs and decide what ships |
| Tuesday: tool stand-ins | `promptfoo/` (4), `judge_standin.py`, `rai_checks.py`, `rai_eval.py` | Run the Promptfoo, judge and RAI jobs without Node.js, a key or a live model |
| Wednesday: production | `prod_sim.py`, `tracing.py`, `samples/double_review.csv` | Simulate production traffic, read traces, review answers |

**Everything here is fictional and illustrative.** The "models" are rule-based stand-ins, the model provider is fake (no account, key or cost), and the production traffic is simulated. Rates and numbers come from these stand-ins, chosen for teaching, not from measurements. The one exception is the optional `4-live-lab/` folder, which can also ask a **real** model (see below).

**Not the same files as Week 10.** ShopHelp is the same product, but this week's code is a new version built for pipeline work: `app.py` (configuration and versioned prompts), `call_model.py` (replay, record and live modes) and `provider.py` (a fake provider). Replies are JSON with `answer` and `policy_refs`, as in Week 10's LLM app.

The policy changed too. ShopHelp's `store_policy.md` and `messages.py` are this week's own versions. The rules are still S-01 to S-10, but the numbers point to different rules than in Week 10 (for example, S-03 is now standard shipping). The wording changed as well: there are new rules for damaged items (S-06), order tracking (S-07) and privacy (S-08), and Week 10's rules about original packaging and refunds to the original payment method are gone. Some fixed replies are worded differently. Don't copy Week 10 files into these folders; always use this week's files.

You don't need to read every file. Each handout's Before Class section names the few files to open that day. `FILES.md` lists every file with its purpose and the lectures that use it.

## How to use

1. **Before each day**, copy that day's folder (e.g. `1-monday`) into your `week11` folder, **keeping its name**. Each day folder is complete on its own: the starter files plus the finished files from the days before it, so a missed day never leaves you stuck.
2. Install once: `pip install "pytest>=8" pyyaml` (Python 3.10 or later).
3. Run every command **from inside that day's folder**. Check the setup with:

   ```text
   python -c "import rai_models; print(rai_models.PolicyModel().ask('How much is express shipping?'))"
   ```

   ```text
   {'answer': 'Express shipping costs $9.99 and takes 1-2 business days.', 'policy_refs': ['S-04']}
   ```

4. In each lecture you create new files named `lNN_...py` or `test_lNN_...py`. They never replace a starter file. Run each Consolidated File and compare with its **Checkpoint**.

| Day folder | Lectures | Already in the folder | You write |
|---|---|---|---|
| `1-monday` | 01 Bias and Fairness Foundations, 02 Testing for Bias, 03 Content Safety | The starter files | `l01_style_audit.py`, `l01_fairness.py`, `l02_variants.py`, `l03_toxicity.py`, `l03_harm.py` |
| `2-tuesday` | 04 Pipeline Foundations, 05 Tooling in the Pipeline, 06 Hardening and Gating | The starter files and Monday's finished `l01`–`l03` files | `l04_evaluate.py`, `l04_select_suites.py`, `l04_thresholds.py`, `l05_promptfoo_check.py`, `l05_judge.py`, `l05_compare.py`, `l06_security_eval.py`, `l06_drift.py`, `l06_gate.py` |
| `3-wednesday` | 07 Observability Foundations, 08 Tools and Dashboards, 09 Enterprise Governance | The starter files and the finished `l01`–`l06` files | `l07_show_trace.py`, `l07_monitor.py`, `l08_traceable.py`, `l08_span_query.py`, `l08_dashboard.py`, `l09_audit.py`, `l09_review.py`, `l09_evidence.py` |

The day folders hold no generated results. On Wednesday, run `python l04_evaluate.py v2.0` before Lecture 09, as its Before Class says, so `reports/golden.json` exists.

## Modes and environment variables

Tuesday's model calls go through `call_model.py`, which has three modes, set by `SHOP_LLM_MODE`:

| Mode | Where the answer comes from |
|---|---|
| `replay` (the default) | `recordings/`: saved replies, free and the same every run |
| `record` | The fake provider; the replies are saved to `recordings/` (`record_all.py` refuses to run in any other mode) |
| `live` | The fake provider, every time; nothing is saved (what a scheduled pipeline run does) |

Two more variables change the fake provider: `SHOP_LLM_LATEST` moves the `shop-llm-latest` alias to another snapshot, and `SHOP_LLM_FAIL=timeout` simulates an outage. To set a variable the same way on Windows, macOS and Linux, use `env_run.py`:

```text
python env_run.py SHOP_LLM_MODE=live -- python l04_evaluate.py v2.0
```

Everything before `--` is a variable; everything after it is the command.

## What's in `4-live-lab/` (optional)

The folder for `live-model-lab.md`, an optional lab after Lecture 09 that runs the week's checks, pipeline and monitor on a **real model**, through Claude Code with each person's own Claude login (as in Weeks 9 and 10). It holds everything from `3-wednesday`, the finished `l01`–`l06` files, Lecture 07's finished `l07_show_trace.py` and `l07_monitor.py`, and:

| File | What it does |
|---|---|
| `ai.py` | Week 9's `call_ai()`: Claude Code mode (`AI_CLAUDE_CODE`), offline mode (`AI_OFFLINE`), copy-paste or API mode |
| `real_shop.py` | The real ShopHelp: the `claude-live` route, `RealShopHelp` (same `ask()` as Monday's stand-ins) and `ask_all()` |
| `provider.py`, `app.py` | Tuesday's files with two additions: the model name `claude-live` goes to `real_shop.py`, and `SHOP_LLM_MODEL` overrides the model in `config.json` |
| `live_pipeline.py` | Tuesday's pipeline jobs and gate on the real model in one command; `--quick`, `--fresh`, a prompt version |
| `save_for_offline.py` | For the trainer: copies live answers from `replies/shophelp/` to `saved_replies/shophelp/` for offline mode |

Without `SHOP_LLM_MODEL=claude-live`, everything in the folder gives the same results as `3-wednesday`. A real-model run needs both variables: `python env_run.py SHOP_LLM_MODE=live SHOP_LLM_MODEL=claude-live -- python l04_evaluate.py v2.0`. Live answers are saved in `replies/shophelp/` and reused. **Offline mode needs `saved_replies/shophelp/`, which is empty in the starter:** follow the **Trainer Setup** checklist at the end of `live-model-lab.md` (one full run in Claude Code mode, then `python save_for_offline.py`).

Promptfoo, DeepEval, LangSmith, Arize and Phoenix code in the handouts is shown for reference and labelled **not run in class** (they need Node.js, an account, an install or a judge model with a key). Local stand-ins give the Checkpoint output.

## Files your scripts create

`reports/` (evaluation reports), `output.json` and `promptfoo/golden_tests.yaml` (Tuesday), and `prod/` (traces, dashboard, audit database, Wednesday). In `4-live-lab/`: `replies/shophelp/` (live answers), `prompts/shophelp/` (copy-paste mode only) and `live/traces.jsonl`. You can delete these at any time and regenerate them by rerunning the scripts. Never delete `recordings/` or `baseline/`: they are starter files.

## Troubleshooting

| Problem | Fix |
|---|---|
| `FileNotFoundError` for a data file or `config.json` | Run commands from inside the day folder (`cd week11/2-tuesday`, for example) |
| `ModuleNotFoundError: No module named 'yaml'` (or `pytest`) | `pip install pyyaml pytest` |
| `SHOP_LLM_MODE=live` "is not recognized" (Windows) | Use `python env_run.py SHOP_LLM_MODE=live -- python ...` |
| `SETUP ERROR ... no recording` for v2.0 or v2.1 | You edited a prompt, the policy or `config.json`; restore the starter file, or re-record on purpose with `record_all.py` |
| `l05_compare.py` or `l06_drift.py` shows a fingerprint change for v2.0 | `store_policy.md`, `prompts/` or `config.json` was edited; restore the starter files |
| `no such table: ai_audit_log` | Run `l09_audit.py` before `l09_review.py` and `l09_evidence.py` |
| `database is locked`, or (Windows) `PermissionError: [WinError 32]` | Close any other program that has `prod/audit.db` open, then rerun |
| `l09_evidence.py` shows MISSING for quality evidence, or a different prompt version | Run `python l04_evaluate.py v2.0` so `reports/golden.json` holds v2.0 |
| Missed a day | Copy the next day's folder from `starter/`: it already holds the finished files from the days before |
| Output differs from a Checkpoint | Compare your file with the handout's Consolidated File, and check you ran the earlier steps in order (some scripts read reports written by others) |
