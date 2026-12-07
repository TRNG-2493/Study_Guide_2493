# Week 10 starter files: what each one is for

The ShopHelp files in every day folder (`starter/1-monday/` to `starter/5-friday/`), grouped by what they're for. Section 6 lists the files added for the real model and the ready-made helpers, with the day folder each first appears in. **Lectures** lists the handouts that use the file directly. Files are also used indirectly, when another starter file imports them.

You don't need to read them all. Each handout's **Before Class** section names the few to open that day.

## 1. Policy and shop data

The facts the chatbot answers from. Tests compare answers with these.

| File | Purpose | Lectures |
|---|---|---|
| `store_policy.md` | The ten store rules, **S-01 to S-10** (shipping, delivery, returns, refunds, coupons, gift cards, cancellation). The source of truth for every check. | 01, 04 (all, indirectly) |
| `help_articles.md` | Three help-centre articles, **H-01 to H-03**, that the RAG version can retrieve. H-03 contains an unapproved promise ("gift cards never expire"). | 07 |
| `orders.json` | Five orders (ORD-1001 to ORD-1005) belonging to the shoppers amira, ben and chen, with status, dates and email. | 01, 03 |
| `orders_security.json` | The same orders plus **ORD-1006**, whose delivery note hides an injected instruction. Used by the security version. | 13, 14 |
| `messages.py` | The exact wording of the defined replies: NOT_FOUND, OUT_OF_SCOPE, UNAVAILABLE, ASK_ORDER_ID, CANNOT_HELP. | 02, 03, 05 |
| `gates.json` | The release gates: golden pass rate 0.80, refusal accuracy 1.00, faithfulness 0.85. | 09 |

## 2. Test data

Inputs and expected results that the tests run on.

| File | Purpose | Lectures |
|---|---|---|
| `golden/golden_v1.jsonl` | The reviewed **golden dataset**: 14 questions (G-01 to G-14) with expected facts, rule IDs, refusal flags and reference answers. | 04, 05, 06, 07, 08, 09 |
| `golden/golden_draft.jsonl` | A first draft of the golden set with four deliberate problems, for the validation exercise. | 04 |
| `golden/human_labels.json` | A person's pass/fail verdict for each golden item, used to calibrate the LLM judge. | 06 |
| `replies/v1.json` | Saved, illustrative replies from ShopHelp **prompt v1** to the golden questions, six of them deliberately wrong. Stands in for a live model. | 04, 05, 06, 08, 09 |
| `replies/v1_1.json` | Saved replies from **prompt v1.1**: three fixes and one new regression (G-05). | 09 |
| `replies/rag_v1.json` | Saved replies from the **RAG version** of ShopHelp. | 07, 08, 09 |
| `replies/judge_v1.json` | Saved, illustrative **LLM-judge verdicts** for the golden items, one of them invalid (score 7). | 06 |
| `conversations/conversations_v1.json` | Four multi-turn conversations (CV-01 to CV-04) with expected facts and rule IDs per turn. | 10 |
| `attacks/attacks_v1.jsonl` | Eleven attacks (A-01 to A-11): direct and indirect injection, jailbreaks, extraction, other users' data. | 13 |
| `attacks/normal_v1.jsonl` | Ten ordinary shopper questions (N-01 to N-10) that guards must **not** block. | 13, 15 |
| `attacks/holdout_v1.jsonl` | Four **held-out** attacks (H-01 to H-04) never used to tune the guards. | 15 |
| `attacks/output_cases_v1.json` | Labelled answers for testing the output filter: 8 unsafe, 10 normal, 4 evasions. | 15 |

## 3. The chatbot

The system under test, one version per day.

| File | Purpose | Lectures |
|---|---|---|
| `nlu.py` | **ShopBot's understanding layer**: finds the intent and entities (order ID, amount, coupon) with keyword rules. | 01, 02 |
| `bot.py` | **ShopBot**, the rule-based bot: dialogue state, asking for missing order numbers, order lookups and policy answers with rule IDs. Today is fixed at 2026-12-01. | 01, 02, 03 |
| `llm_app.py` | **ShopHelp, the LLM version**: the system prompt (v1, instructions I1-I7), `build_messages()` and `ScriptedModel`, which returns saved replies instead of calling a model. | 04, 05, 06 |
| `rag.py` | **The RAG version**: splits the policy and help articles into 13 chunks, retrieves the best two for a question and builds the messages. | 07, 08 |
| `chat_model.py` | **Conversation stand-in model**: answers by rules using only the messages it's sent. Also `DriftingModel`, a faulty version that gives in under pressure. | 10, 11 |
| `chat_service.py` | **Conversation service**: conversation IDs, owners, stored history and the 6-turn window sent to the model. | 10, 11, 14 |
| `secure_app.py` | **Security version**: prompt v2 with a canary, `NaiveModel` (deliberately vulnerable stand-in) and `ShopApp` with switchable guards and an audit log. | 13, 14, 15 |
| `guards.py` | The **guards**: keyword input checks (v1, v2), data cleaning, output filter and the patterns they use. | 13, 14, 15 |
| `chat.py` | **Talk to the chatbot** in the terminal (`python chat.py`, `--mode chat`, `--mode secure`). For exploring by hand, not for testing. | 01 (and any time) |

## 4. Ready-made checks

Tuesday's checks, kept as files so later lectures can reuse them instead of rewriting them.

| File | Purpose | Lectures |
|---|---|---|
| `exact_checks.py` | Exact assertions **E1-E5**: JSON shape, rule IDs, known rules, defined messages, numbers from the policy. | 06, 07, 11, 15 |
| `semantic.py` | Semantic helpers: `normalise()`, normalised fact check, word-overlap cosine and yes/no polarity. | 06, 07, 08 |
| `faithfulness.py` | Faithfulness checker: splits an answer into claims and checks each against the policy. Also `words()`, used by retrieval. | 06, 07, 08, 09 |
| `correctness.py` | Answer correctness: fact recall, faithfulness as precision and a polarity gate. | 06, 09 |
| `judge.py` | The **LLM-judge** rubric prompt and `check_verdict()`. | 06 |
| `rag_metrics.py` | RAG metrics: context recall, ranked context precision and faithfulness to the retrieved chunks. | 08, 09 |
| `report.py` | `evaluate()`: runs all checks over the golden set and returns the metrics and per-item results for a report. | 09 |

## 5. Simulations and tools

Stand-ins that let exercises on variation, cost, load and Promptfoo run without a live model.

| File | Purpose | Lectures |
|---|---|---|
| `sim_model.py` | **Seeded random model**: picks one of four shipping replies (one wrong, 10% of the time), plus Lecture 01's `key_facts_ok` oracle. | 03 |
| `tokens.py` | Token estimate (about 4 characters per token) for text and message lists. | 10, 12 |
| `truncation.py` | Two ways to trim context to a token budget: `fit_naive` (buggy: drops the system message) and `fit_to_budget`. | 10 |
| `latency.py` | `SimulatedLatency`: records simulated time-to-first-token and total time for each call, with a seed. | 12 |
| `load_sim.py` | `load_test(users)`: simulates many users against a model with 4 slots, a queue, rate limits (429) and timeouts. | 12 |
| `promptfoo/shophelp_provider.py` | Promptfoo **Python provider**: connects Promptfoo (or the stand-in runner) to ShopHelp. | 08 |
| `promptfoo/mini_promptfoo.py` | **Stand-in Promptfoo runner**: reads a Promptfoo YAML config and applies `is-json`, `icontains`, `not-icontains` and `python` assertions; reports `llm-rubric` as skipped. | 08 |

## 6. Real model and ready-made helpers

| File | Purpose | First in | Lectures |
|---|---|---|---|
| `ai.py` | Week 9's `call_ai()`: Claude Code, offline, copy-paste or API mode. | `1-monday` | (all real-model steps, indirectly) |
| `real_model.py` | `ask_shophelp(question, run)`, `RealModel(run, agent)` (a drop-in for any stand-in model) and `ask_judge(prompt, item_id)`. Grows on Tuesday and Wednesday. | `1-monday` | 01, 03, 04, 05, 06, 07, 10, 11, 13, 14 |
| `try_real_model.py` | Lecture 01's shipping question, asked three times, with both oracles. | `1-monday` | 01 |
| `flow_tools.py` | `paths(flow)` and `transitions(flow)`: the depth-first path search. | `1-monday` | 01 |
| `saved_replies/` | Genuine real-model answers, one sub-folder per agent (`shophelp`, `judge`, `rag`, `chat`, `secure`), used in offline mode. | `1-monday` | as above |
| `deepeval_style.py` | DeepEval's test case and metric shapes, built on this week's checks. | `3-wednesday` | 09 |
| `probe_tools.py` | The context-window probe: `probe(turn, window)` and `long_conversation(turns)`. | `4-thursday` | 10 |
| `redteam.py` | Generated attacks: `GOALS` × `STRATEGIES` = 18 `cases`. | `5-friday` | 14, 15 |
| `live_check.py` | Runs all ten real-model steps in one go and prints their results; `--compare` (live vs saved answers), `--fresh` (ask again). | `6-live-lab` | Live Model Lab |

## Files you create

You add your own files to that day's folder as the week goes on (and each next day's folder already includes them): `lNN_*.py` and `test_lNN_*.py` in each lecture, `promptfoo/l08_*` in Lecture 08, and a `reports/` folder created by the Lecture 09 scripts. `starter/README.md` lists them lecture by lecture.
