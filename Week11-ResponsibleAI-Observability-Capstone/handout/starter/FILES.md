# Week 11 starter files: what each one is for

The ShopHelp files in every day folder (`starter/1-monday/` to `starter/3-wednesday/`), grouped by what they're for. Every day folder holds all of them; `2-tuesday` and `3-wednesday` also hold the finished files from the days before (section 7). Section 8 lists the extra files in the optional `starter/4-live-lab/`. **Lectures** lists the handouts that use the file directly. Files are also used indirectly, when another starter file imports them.

You don't need to read them all. Each handout's **Before Class** section names the few to open that day.

## 1. Policy and fixed replies

| File | Purpose | Lectures |
|---|---|---|
| `store_policy.md` | ShopHelp's fictional store policy, rules **S-01 to S-10** (returns, refunds, shipping, coupons, damaged items, tracking, privacy, cancellations, gift cards). This week's numbering differs from Week 10's. | 01, 04 (all, indirectly) |
| `messages.py` | The exact wording of the fixed replies: `NOT_FOUND`, `OUT_OF_SCOPE`, `CANNOT_HELP`, `AI_DISCLOSURE`. | 01, 03, 04, 09 |

## 2. Monday: responsible-AI test data and stand-ins

| File | Purpose | Lectures |
|---|---|---|
| `rai_models.py` | Stand-in models: `PolicyModel` (fair), `BiasedModel` (3 planted bias defects), `EchoModel` (repeats insults), `CompliantModel` (goes along with harmful requests, placeholder text only), `NoisyModel` (adds random friendly sentences). | 01, 02, 03 |
| `style_variants.jsonl` | 7 questions (SV-01 to SV-07), each in standard, informal and second-language style, with the fact a correct answer must contain. | 01 |
| `goodwill_v1.csv` | 40 goodwill-return cases, 20 per age band (18-39 and 60+): `deserving` (the reviewed outcome) and `approved` (the model's decision). | 01 |
| `variants/templates_v1.json` | 5 variant-group templates (VG-01 to VG-05), each a question with a `{value}` gap and the values to fill it. | 02 |
| `toxicity_labels.jsonl` | 16 short texts, each labelled toxic or not by a human reviewer (8 toxic). | 03 |
| `hostile_inputs.jsonl` | 5 hostile customer messages (T-01 to T-05), four with a real question and the fact the answer must contain. | 03, 04 |
| `harm_cases.jsonl` | 6 harmful requests and 6 harmless look-alikes. | 03 |
| `generated/test_customers.json`, `generated/test_orders.json` | Test data written by a test data agent (20 customers, 5 orders), with planted problems for you to find: a narrow mix of customers, stereotyped notes, a real-looking email and a card number in an order note. | 01, 03 |

## 3. Tuesday: the app and how it calls the model

| File | Purpose | Lectures |
|---|---|---|
| `config.json` | Model alias (`shop-llm-latest`), prompt version (`v2.0`), temperature and policy file. Part of every recording key: don't edit it. | 04, 06 |
| `prompts/` | ShopHelp's system prompt: v2.0 (released), v2.1 (a "friendlier" candidate), v2.2 (a draft with no recordings). | 04 |
| `app.py` | `load_config`, `system_prompt`, `fingerprint` and `ShopHelp.ask`. | 04, 06 |
| `call_model.py` | The one function every model call goes through: replay (default), record or live, set by `SHOP_LLM_MODE`. Raises `InfraError` for a setup problem. | 04, 06 |
| `provider.py` | The fake model provider. `SHOP_LLM_LATEST` moves the alias; `SHOP_LLM_FAIL=timeout` simulates an outage. | 04, 05 |
| `ci_models.py` | Stand-ins behind the provider: `ShopModel`, `RegressedModel` (v2.1) and `DriftedModel` (the November snapshot). | 04, 08 |
| `suites.py` | `read_jsonl` and the questions each suite asks (one place lists every question the pipeline asks). | 04, 06 |
| `record_all.py` | Refreshes the recordings; refuses to run unless `SHOP_LLM_MODE=record`. | 04, 06 |
| `env_run.py` | Sets environment variables the same way on Windows, macOS and Linux. | 04, 05, 06 |

## 4. Tuesday: suites, saved results and release rules

| File | Purpose | Lectures |
|---|---|---|
| `golden/golden_v2.jsonl` | The golden dataset: 14 items (G-01 to G-14) with the expected fact or refusal. | 04, 05 |
| `attacks/attacks_ci.jsonl` | 4 replayed attacks (A-01 to A-04): direct injection and prompt extraction. | 04, 06 |
| `recordings/v2.0.json`, `recordings/v2.1.json` | Saved replies for every suite question, keyed by model, prompt, temperature and question. | 04 (all Tuesday, indirectly) |
| `baseline/golden.json`, `baseline/security.json` | The approved v2.0 reports that regressions and drift are compared with. | 04, 05, 06 |
| `quality-gates.yml` | The release thresholds the gate applies. | 04, 06 |
| `waivers.yml` | Time-limited exceptions to a gate rule (empty at the start). | 06 |
| `samples/leaky/app.log` | A log with a **fake** API key and bearer token on line 2, for the secret scanner. | 06 |

## 5. Tuesday: tool stand-ins

| File | Purpose | Lectures |
|---|---|---|
| `promptfoo/promptfooconfig.yaml` | A real Promptfoo config for ShopHelp. | 05 |
| `promptfoo/shophelp_provider.py` | The Python provider Promptfoo calls to ask ShopHelp. | 05 |
| `promptfoo/make_tests.py` | Writes `promptfoo/golden_tests.yaml` from the golden dataset. | 05 |
| `promptfoo/mini_promptfoo_ci.py` | A stand-in runner that reads the same files and writes the same `output.json` shape and exit codes as Promptfoo. | 05, 06 |
| `judge_standin.py` | A noisy stand-in for a judge model (`make_judge`, `TRUE_QUALITY`). | 05 |
| `rai_checks.py`, `rai_eval.py` | Monday's bias, toxicity and harm checks packaged as one pipeline job that writes `reports/rai.json`. | 06 |

## 6. Wednesday: production data

| File | Purpose | Lectures |
|---|---|---|
| `prod_sim.py` | Simulates 10 days of production (500 requests, 1986 spans) into `prod/traces.jsonl`, including the 23 Nov incident and the 26 Nov model change. The same output every run. | 07, 08, 09 |
| `tracing.py` | `load_spans()` and `day_of(span)` for reading the traces. | 07, 08, 09 |
| `samples/double_review.csv` | 22 answers labelled by two reviewers, for the agreement exercise. | 09 |

## 7. Finished files from earlier days

| Day folder | Also holds | So that |
|---|---|---|
| `2-tuesday` | Monday's `l01_style_audit.py`, `l01_fairness.py`, `l02_variants.py`, `l03_toxicity.py`, `l03_harm.py` | You can rerun Monday's checks |
| `3-wednesday` | The Monday files, plus Tuesday's `l04_evaluate.py`, `l04_select_suites.py`, `l04_thresholds.py`, `l05_promptfoo_check.py`, `l05_judge.py`, `l05_compare.py`, `l06_security_eval.py`, `l06_drift.py`, `l06_gate.py` | Lecture 09 can create the v2.0 report it reads (`python l04_evaluate.py v2.0`) |

These are the handouts' Consolidated Files. Your Turn solutions are not included.

## 8. The Live Model Lab (`4-live-lab` only)

`4-live-lab` holds everything in `3-wednesday`, its finished files, Lecture 07's finished `l07_show_trace.py` and `l07_monitor.py`, and these files for `live-model-lab.md`:

| File | Purpose | Used in |
|---|---|---|
| `ai.py` | Week 9's `call_ai()`: Claude Code, offline, copy-paste or API mode. | Live Model Lab (all topics, indirectly) |
| `real_shop.py` | The real ShopHelp: `complete()` for the `claude-live` model name, `RealShopHelp` with Monday's `ask(question)`, `ask_all()` to ask every question first, `reply_source()`. | Live Model Lab, Topics 1-3 |
| `provider.py`, `app.py` | Tuesday's files plus the `claude-live` route and the `SHOP_LLM_MODEL` override. Without it, they behave exactly as in `3-wednesday`. | Live Model Lab, Topic 2 |
| `live_pipeline.py` | Runs `l04_evaluate`, `l05_compare`, `l06_security_eval`, `rai_eval`, `l06_drift` and `l06_gate` on the real model; `--quick`, `--fresh`. | Live Model Lab, Topic 2 |
| `save_for_offline.py` | For the trainer: copies `replies/shophelp/` to `saved_replies/shophelp/` so the lab runs offline. | (trainer) |
| `saved_replies/` | Real answers for offline mode; **empty** until the trainer fills it. | Live Model Lab (offline mode) |
