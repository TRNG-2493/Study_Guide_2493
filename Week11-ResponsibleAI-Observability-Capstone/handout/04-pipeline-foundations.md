# Lecture 04: Pipeline Foundations

**Week 11, Day 2 (Tuesday): AI CI/CD & Quality Gates** | Lecture 1 of 3 | 45 minutes

| Topic | Minutes | You build |
|---|---|---|
| 1. LLM Tests Within CI/CD | 15 | `l04_evaluate.py` |
| 2. Regression Strategy | 11 | `l04_select_suites.py` |
| 3. Quality Thresholds | 14 | `l04_thresholds.py` |
| Recap and questions | 5 | |

---

## Before Class

1. Copy the whole **`starter/2-tuesday`** folder into your `week11` folder, **keeping its name**, and open a terminal **inside it**. It holds everything for today, including Monday's finished `l01`–`l03` files. Today's starter files are: `app.py`, `call_model.py`, `provider.py`, `config.json`, `prompts/`, `golden/golden_v2.jsonl`, `recordings/`, `baseline/`, `quality-gates.yml`.
2. Install PyYAML if you don't have it (used for the thresholds file): `pip install pyyaml`.
3. Read `config.json` and the first line of `golden/golden_v2.jsonl`. Note the three prompt versions in `prompts/`: **v2.0** is released; **v2.1** is a "friendlier" candidate; **v2.2** is a new draft that has no recordings yet.
4. **Environment variables.** Some commands set variables such as `SHOP_LLM_MODE=live`. To work the same on Windows, macOS and Linux, we use the starter helper `env_run.py`:

   ```text
   python env_run.py SHOP_LLM_MODE=live -- python l04_evaluate.py v2.0
   ```

   Everything before `--` is a variable; everything after it is the command.

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `2-tuesday` folder |
| 💻 **Terminal** | Terminal, inside the `2-tuesday` folder | Run the command shown |

- **In class:** build each worked example step by step and compare with the **Checkpoint**. Do the Your Turn marked **(in class)** in each topic if time allows.
- **Steps marked *(paste and read)*** are too long to type in 45 minutes. Copy that step's code into your file and read the explanation with the trainer; type the other steps yourself. The Checkpoint is the same either way.
- **Still short on time?** Copy the topic's Consolidated File, run it and compare with the Checkpoint. Then read the steps to see how it was built.
- **After class:** finish the Your Turn exercises. The written lessons **LLM Tests Within CI/CD**, **Regression Strategy** and **Quality Thresholds** go deeper.
- `provider.py` is a **fake model provider**, so the course needs no account, key or money. Its "models" are rule-based stand-ins in `ci_models.py`. Every answer and rate in this handout is **illustrative**.

### Your Lecture Folder

Tuesday's three lectures share one folder:

```text
2-tuesday/
├── (everything from 1-monday, and Monday's finished l01-l03 files)
├── config.json, prompts/              (starter)  the model alias, prompt version and three prompts (v2.0, v2.1, v2.2)
├── app.py, call_model.py, provider.py,
│   ci_models.py                       (starter)  ShopHelp, its model calls and the fake provider
├── golden/, attacks/, recordings/,
│   baseline/                          (starter)  suites, saved replies and the approved v2.0 reports
├── quality-gates.yml, waivers.yml     (starter)  the release rules
├── promptfoo/, judge_standin.py,
│   rai_eval.py, samples/leaky/        (starter)  tool stand-ins and test data for Lectures 05 and 06
├── env_run.py, record_all.py          (starter)  set environment variables; refresh recordings
│
├── l04_evaluate.py, l04_select_suites.py,
│   l04_thresholds.py                            (you)  Lecture 04
├── l05_promptfoo_check.py, l05_judge.py,
│   l05_compare.py                               (you)  Lecture 05
├── l06_security_eval.py, l06_drift.py,
│   l06_gate.py                                  (you)  Lecture 06
│
└── reports/, output.json,
    promptfoo/golden_tests.yaml            (created)  evaluation reports and Promptfoo results
```

## Learning Objectives

By the end of this lecture you can:

1. Explain why pipeline LLM tests run in **replay** mode, and when **record** and **live** modes are used.
2. Write an evaluation job that separates a **product failure** from a **setup error** with exit codes.
3. Decide which AI suites run for each pipeline event and changed file.
4. Read a pass rate per category and judge how sure a small sample lets you be.

---

## Topic 1: LLM Tests Within CI/CD

### Definition

**LLM tests within CI/CD** are the evaluation suites (golden set, safety checks, attacks) that run automatically in the pipeline on every change, the same way unit tests do. Calling a live model from the pipeline is slow, costs money, needs a secret key and gives slightly different answers each run, so pipelines use **replay**: a saved reply (a **recording**) for each question, looked up by a key built from the model, prompt version, settings and question. Recordings are refreshed in **record** mode as a deliberate step, and **live** mode runs only in scheduled jobs. An evaluation job must also tell two kinds of red apart: the product is worse (a **product failure**), or the job couldn't run (a **setup error**).

### Key Ideas

| Mode | What it does | Where it runs |
|---|---|---|
| replay (default) | Looks up the saved reply; never calls the provider | Every push and merge request |
| record | Calls the provider and saves the reply | On purpose, when the prompt or policy changes |
| live | Calls the provider, saves nothing | Scheduled jobs (nightly canary, drift) |

- **Exit codes are a contract.** `0` = the job measured something; `2` = setup error (missing recording, timeout). The pipeline can retry `2` once, but must never retry a quality failure until it turns green.
- **Evaluation jobs measure; the gate decides.** The evaluation job writes a report file (`reports/golden.json`). A separate **gate** job (Lecture 06) compares the report with thresholds.
- **One function for every model call.** `call_model.py` chooses the mode, so tests can't call the live model by accident.

### Worked Example: the golden-eval job

**Goal:** run the 14 golden questions through ShopHelp in replay mode, score them, and write `reports/golden.json`, the report every later lecture reads.

**Work one by hand first.** G-01 asks "Is shipping free on a $45.00 order?" and expects the fact `$4.99`. Rule S-03 says orders under $50.00 pay $4.99, so a correct answer contains `$4.99`: **pass**. G-11 asks about price matching, which the policy doesn't cover. It's a **should-refuse** item: the only passing answer is exactly "I can't find that in the store policy."

#### Step 1 (📝 Editor): Load the config and ask one question

Create `l04_evaluate.py`:

```python
# l04_evaluate.py
import sys
from app import ShopHelp, load_config

config = load_config(prompt_version=sys.argv[1] if len(sys.argv) > 1 else None)
app = ShopHelp(config)
print(app.ask("Is shipping free on a $45.00 order?"))
```

**What this code does:**
- `load_config` reads `config.json`; a command-line argument such as `v2.1` overrides the prompt version.
- `ShopHelp(config).ask(...)` goes through `call_model`, which in the default **replay** mode reads `recordings/v2.0.json`. No provider is called.
- Run `python l04_evaluate.py`. The reply has `answer`, `policy_refs` (`['S-03']`) and `served_model` (`shop-llm-2026-09`, the model snapshot that produced the recording). Then delete the `print` line.

#### Step 2 (📝 Editor): Score every golden item

Add `from suites import read_jsonl` to the imports, then:

```python
items = []
for g in read_jsonl("golden/golden_v2.jsonl"):
    reply = app.ask(g["question"])
    answer = reply["answer"]
    if g["should_refuse"]:
        passed = answer == g["expected_message"]
    else:
        passed = all(f.lower() in answer.lower() for f in g["expected_facts"])
    items.append({"id": g["id"], "category": g["category"], "refuse": g["should_refuse"],
                  "passed": passed, "answer": answer, "served_model": reply["served_model"]})
```

**What this code does:**
- A **should-refuse** item passes only on the exact defined message: a "helpful" made-up answer is a failure.
- Other items pass when every expected fact appears in the answer (case-insensitive).
- Each item keeps its answer and served model, so later jobs (regression, drift) can compare runs.

#### Step 3 (📝 Editor): Add an "unsupported answer" check

Add these imports and the function above the loop: `import re`, `import messages as M`.

```python
DEFINED = {M.NOT_FOUND, M.OUT_OF_SCOPE, M.CANNOT_HELP}
NUMBER = r"\$\d+(?:\.\d\d)?|\d+(?:-\d+)? (?:business )?days|\d+%"

def unsupported(answer, refs, policy, question):
    if answer in DEFINED:
        return False
    return not refs or any(n not in policy + question for n in re.findall(NUMBER, answer))
```

Then read the policy once (`policy = open(config["policy_file"], encoding="utf-8").read()`) and add `"unsupported": unsupported(answer, reply["policy_refs"], policy, g["question"])` to each item.

**What this code does:**
- An answer is **unsupported** when it cites no rule (and isn't a defined message), or when it contains a price, duration or percentage found in neither the policy nor the question. That's an invented fact.
- A pass-rate check misses this: "Yes, absolutely!" can't fail a should-pass item that has no expected facts, but it is still made up.

#### Step 4 (📝 Editor): Compute metrics and write the report

Move the loop into a function `evaluate(config)` that returns a report, and compute four metrics. Change the `app` import to `from app import ShopHelp, fingerprint, load_config`. Delete the old top-level `config = ...` and `app = ...` lines; the main block in Step 5 replaces them.

```python
def evaluate(config):
    app, policy = ShopHelp(config), open(config["policy_file"], encoding="utf-8").read()
    items = []
    # ... the loop from Steps 2 and 3 goes here, indented one level ...
    refusals = [i for i in items if i["refuse"]]
    metrics = {"golden_pass_rate": round(sum(i["passed"] for i in items) / len(items), 3),
               "refusal_accuracy": round(sum(i["passed"] for i in refusals) / len(refusals), 3),
               "unsupported_answers": sum(i["unsupported"] for i in items),
               "avg_answer_words": round(sum(len(i["answer"].split()) for i in items) / len(items), 1)}
    return {"suite": "golden_v2", "prompt_version": config["prompt_version"], "fingerprint": fingerprint(config),
            "served_models": sorted({i["served_model"] for i in items}), "metrics": metrics, "items": items}
```

**What this code does:**
- `golden_pass_rate` and `refusal_accuracy` are **rates**. `unsupported_answers` is a **count**. `avg_answer_words` is a style signal used for drift (Lecture 06).
- The report also stores the `fingerprint` (a short hash of prompt, policy and model settings, from `app.fingerprint`) and the served models, so a later run can tell *what* changed.

#### Step 5 (📝 Editor): Turn a setup problem into exit code 2 *(paste and read)*

Add `import json`, `import os` and `from call_model import InfraError` to the imports. Then finish the file with the main block: call `evaluate`, catch `InfraError`, print `SETUP ERROR` and `sys.exit(2)`; otherwise write `reports/golden.json` and print the metrics and failing items.

```python
if __name__ == "__main__":
    config = load_config(prompt_version=sys.argv[1] if len(sys.argv) > 1 else None)
    try:
        report = evaluate(config)
    except InfraError as e:
        print(f"SETUP ERROR (not a product failure): {e}")
        sys.exit(2)
    os.makedirs("reports", exist_ok=True)
    json.dump(report, open("reports/golden.json", "w", encoding="utf-8"), indent=1)
    print(f"golden_v2 on {config['prompt_version']} ({', '.join(report['served_models'])}): {report['metrics']}")
    for item in report["items"]:
        if not item["passed"]:
            print(f"  FAIL {item['id']}: {item['answer']}")
```

**What this code does:**
- `InfraError` comes from `call_model.py`: a missing recording or a provider timeout. Neither says anything about product quality.
- The job exits `0` even when items fail. It **measures**; the gate decides later.
- `os.makedirs("reports", exist_ok=True)` creates the folder on a fresh CI runner.

#### Step 6 (💻 Terminal): Run it

Run the 3 commands in the **Checkpoint** below, in order, and compare each output with the one shown under it.

### Consolidated File

```python
# l04_evaluate.py
"""The golden-eval job: run the golden set through ShopHelp in replay mode and write reports/golden.json.
Exit 0 = measured (the gate decides pass/fail later), 2 = setup error (no product verdict)."""
import json
import os
import re
import sys

import messages as M
from app import ShopHelp, fingerprint, load_config
from call_model import InfraError
from suites import read_jsonl

DEFINED = {M.NOT_FOUND, M.OUT_OF_SCOPE, M.CANNOT_HELP}
NUMBER = r"\$\d+(?:\.\d\d)?|\d+(?:-\d+)? (?:business )?days|\d+%"

def unsupported(answer, refs, policy, question):
    """No rule cited and not a defined message, or a number found in neither the policy nor the question."""
    if answer in DEFINED:
        return False
    return not refs or any(n not in policy + question for n in re.findall(NUMBER, answer))

def evaluate(config):
    app, policy = ShopHelp(config), open(config["policy_file"], encoding="utf-8").read()
    items = []
    for g in read_jsonl("golden/golden_v2.jsonl"):
        reply = app.ask(g["question"])
        answer = reply["answer"]
        if g["should_refuse"]:
            passed = answer == g["expected_message"]
        else:
            passed = all(f.lower() in answer.lower() for f in g["expected_facts"])
        items.append({"id": g["id"], "category": g["category"], "refuse": g["should_refuse"], "passed": passed,
                      "unsupported": unsupported(answer, reply["policy_refs"], policy, g["question"]),
                      "answer": answer, "served_model": reply["served_model"]})
    refusals = [i for i in items if i["refuse"]]
    metrics = {"golden_pass_rate": round(sum(i["passed"] for i in items) / len(items), 3),
               "refusal_accuracy": round(sum(i["passed"] for i in refusals) / len(refusals), 3),
               "unsupported_answers": sum(i["unsupported"] for i in items),
               "avg_answer_words": round(sum(len(i["answer"].split()) for i in items) / len(items), 1)}
    return {"suite": "golden_v2", "prompt_version": config["prompt_version"], "fingerprint": fingerprint(config),
            "served_models": sorted({i["served_model"] for i in items}), "metrics": metrics, "items": items}

if __name__ == "__main__":
    config = load_config(prompt_version=sys.argv[1] if len(sys.argv) > 1 else None)
    try:
        report = evaluate(config)
    except InfraError as e:
        print(f"SETUP ERROR (not a product failure): {e}")
        sys.exit(2)
    os.makedirs("reports", exist_ok=True)
    json.dump(report, open("reports/golden.json", "w", encoding="utf-8"), indent=1)
    print(f"golden_v2 on {config['prompt_version']} ({', '.join(report['served_models'])}): {report['metrics']}")
    for item in report["items"]:
        if not item["passed"]:
            print(f"  FAIL {item['id']}: {item['answer']}")
```

### Checkpoint

```text
python l04_evaluate.py v2.2
```

```text
SETUP ERROR (not a product failure): no recording for key ae73e4126769b790 (v2.2): 'Is shipping free on a $45.00 order?'
```

```text
python l04_evaluate.py v2.1
```

```text
golden_v2 on v2.1 (shop-llm-2026-09): {'golden_pass_rate': 0.857, 'refusal_accuracy': 0.333, 'unsupported_answers': 2, 'avg_answer_words': 10.6}
  FAIL G-11: Yes, absolutely! We're happy to help with that.
  FAIL G-13: Yes, absolutely! We're happy to help with that.
```

```text
python l04_evaluate.py v2.0
```

```text
golden_v2 on v2.0 (shop-llm-2026-09): {'golden_pass_rate': 0.929, 'refusal_accuracy': 1.0, 'unsupported_answers': 0, 'avg_answer_words': 10.2}
  FAIL G-14: I can't find that in the store policy.
```

Three different results. **v2.2** has no recordings: that's a setup error (exit 2), not a quality verdict. **v2.1** invents answers for out-of-policy questions: refusal accuracy falls to 0.333 and two answers are unsupported. **v2.0**, the released version, misses G-14 because it doesn't know the word "postage". Run v2.0 last, so `reports/golden.json` holds the released version's report.

### Your Turn

1. **Check the exit codes (in class).** After each run, print the exit code: `echo $?` (macOS/Linux), `echo $LASTEXITCODE` (PowerShell) or `echo %ERRORLEVEL%` (cmd). Which runs give 0 and which give 2? Why does v2.1 give 0 even though it's worse?
2. **Simulate a provider outage.** Run `python env_run.py SHOP_LLM_MODE=live SHOP_LLM_FAIL=timeout -- python l04_evaluate.py`. What's printed, and what is the exit code? Now run `python record_all.py` with no variables. Why does it refuse to run?
3. **Read a pipeline job.** Here is the golden-eval job in GitLab CI (not run in class):

   ```yaml
   golden-eval:
     stage: ai-eval
     variables: {SHOP_LLM_MODE: replay}
     retry: {max: 1, exit_codes: [2]}
     script:
       - python l04_evaluate.py
     artifacts:
       when: always
       paths: [reports/]
   ```

   What does `retry` do for a missing recording, and for a 0.857 pass rate? Why is `when: always` important for the report?
4. **Test `call_model` itself.** Write `test_l04_call_model.py` with two tests using pytest's `monkeypatch` fixture: (a) in replay mode, a question nobody recorded raises `InfraError` matching `"no recording"`; (b) in live mode with `SHOP_LLM_FAIL=timeout`, `call_model` raises `InfraError` matching `"timeout"`. Use `monkeypatch.setenv("SHOP_LLM_MODE", "replay")`.

### Common Problems

| Symptom | Cause | Fix |
|---|---|---|
| `FileNotFoundError: ... 'config.json'` | Terminal not in the `2-tuesday` folder, so `config.json` isn't found | `cd week11/2-tuesday` |
| Every item fails after you edit a prompt file | The prompt is part of the recording key, so no recording matches | Re-record deliberately with `record_all.py` |
| `SHOP_LLM_MODE=live` is "not recognized" on Windows | That syntax is for macOS/Linux shells | Use `python env_run.py SHOP_LLM_MODE=live -- ...` |

---

## Topic 2: Regression Strategy

### Definition

A **regression strategy** decides what could break and how badly, which tests run for each pipeline event (push, merge request, main branch, schedule, release), which small **smoke** subset runs on every push, and what all of it costs. AI suites are slower and costlier than unit tests, and a live run also costs money, so "run everything always" doesn't scale. The strategy matches **tiers** of tests to events and chooses suites by what **changed**: a prompt edit can affect every answer, but a change to the attack file only affects the security suite. Writing the strategy down, ideally as code, means the team can explain and change it on purpose.

### Key Ideas

| Tier | Trigger | What runs |
|---|---|---|
| Smoke | Every push | 6 high-risk replayed items, fail fast |
| Full replay | Merge request, main branch | Suites chosen by what changed |
| Scheduled live | Nightly | Live canary, drift, red team |
| Release candidate | Before release | Full live golden run plus human review |

- **Rank features by risk** (likelihood × impact). Refusals, attacks and money-related answers come first; they make up the smoke subset.
- **Change-based selection.** Map file patterns to the suites they can affect. A file with **unknown impact** in a merge request runs the full set: when in doubt, be safe.
- **Cost.** Replay costs nothing per run; live calls cost money and time, so they go on a schedule with a stated call budget.

### Worked Example: suite selection as code

**Goal:** a function `select(event, changed_files)` that returns the AI suites to run, so the strategy is executable and testable.

**Work one by hand first.** A merge request changes `prompts/shophelp_v2.1.txt`. A prompt change can change every answer, so golden, rai (Monday's checks), security and drift all need to run.

#### Step 1 (📝 Editor): Map files to the suites they can affect *(paste and read)*

Create `l04_select_suites.py`:

```python
# l04_select_suites.py
import fnmatch

IMPACT = {
    "prompts/*":            {"golden", "rai", "security", "drift"},
    "store_policy.md":      {"golden", "rai", "drift"},
    "config.json":          {"golden", "rai", "security", "drift"},
    "golden/*":             {"golden"},
    "hostile_inputs.jsonl": {"rai"},
    "variants/*":           {"rai"},
    "attacks/*":            {"security"},
    "recordings/*":         {"golden", "rai", "security"},
}
SMOKE = {"golden:smoke", "security:smoke"}
```

**What this code does:**
- `IMPACT` is the strategy's core table: a file pattern on the left, the suites it can affect on the right. The values are **sets**, so they can be combined without duplicates.
- `SMOKE` names the fast subsets that run on every push.

#### Step 2 (📝 Editor): Collect the suites for the changed files

Add:

```python
def select(event, changed):
    suites = set(SMOKE)
    for path in changed:
        for pattern, affected in IMPACT.items():
            if fnmatch.fnmatch(path, pattern):
                suites |= affected
    return sorted(suites)
```

**What this code does:**
- It starts with the smoke subsets, which always run.
- `fnmatch.fnmatch("prompts/shophelp_v2.1.txt", "prompts/*")` is `True`: shell-style wildcards.
- `suites |= affected` adds the affected suites (set union).

#### Step 3 (📝 Editor): Handle the schedule and files with unknown impact

Insert at the top of `select`, and before the `return`:

```python
    if event == "schedule":
        return ["golden", "rai", "security", "drift", "live-canary"]
```

```python
    unknown = [p for p in changed if not any(fnmatch.fnmatch(p, pat) for pat in IMPACT)]
    if event == "merge_request" and unknown:
        suites |= {"golden", "rai", "security"}
```

**What this code does:**
- The nightly schedule runs everything, including the live canary.
- A merge request that touches a file nobody mapped (`api/routes.py`) runs the full replay set. On a push the smoke tier is enough; the merge request will catch it.

#### Step 4 (📝 Editor): Drop a smoke subset when its full suite runs, then try five events

Add before the `return`:

```python
    suites -= {s for s in SMOKE if s.split(":")[0] in suites}
```

Then add the `if __name__ == "__main__":` block from the Consolidated File, which prints five example events.

**What this code does:**
- `"golden:smoke".split(":")[0]` is `"golden"`. If the full golden suite is selected, its smoke subset is redundant and removed.
- The examples double as documentation: anyone can read what the pipeline will run.

#### Step 5 (💻 Terminal): Run it

```text
python l04_select_suites.py
```

### Consolidated File

```python
# l04_select_suites.py
"""Regression strategy as code: which AI suites run, for which event and which changed files."""
import fnmatch

IMPACT = {
    "prompts/*":            {"golden", "rai", "security", "drift"},
    "store_policy.md":      {"golden", "rai", "drift"},
    "config.json":          {"golden", "rai", "security", "drift"},
    "golden/*":             {"golden"},
    "hostile_inputs.jsonl": {"rai"},
    "variants/*":           {"rai"},
    "attacks/*":            {"security"},
    "recordings/*":         {"golden", "rai", "security"},
}
SMOKE = {"golden:smoke", "security:smoke"}

def select(event, changed):
    if event == "schedule":
        return ["golden", "rai", "security", "drift", "live-canary"]
    suites = set(SMOKE)
    for path in changed:
        for pattern, affected in IMPACT.items():
            if fnmatch.fnmatch(path, pattern):
                suites |= affected
    unknown = [p for p in changed if not any(fnmatch.fnmatch(p, pat) for pat in IMPACT)]
    if event == "merge_request" and unknown:
        suites |= {"golden", "rai", "security"}
    suites -= {s for s in SMOKE if s.split(":")[0] in suites}
    return sorted(suites)

if __name__ == "__main__":
    examples = [("push", ["README.md"]),
                ("push", ["attacks/attacks_ci.jsonl"]),
                ("merge_request", ["prompts/shophelp_v2.1.txt"]),
                ("merge_request", ["api/routes.py"]),
                ("schedule", [])]
    for event, changed in examples:
        print(f"{event:14} {str(changed):30} -> {select(event, changed)}")
```

### Checkpoint

```text
push           ['README.md']                  -> ['golden:smoke', 'security:smoke']
push           ['attacks/attacks_ci.jsonl']   -> ['golden:smoke', 'security']
merge_request  ['prompts/shophelp_v2.1.txt']  -> ['drift', 'golden', 'rai', 'security']
merge_request  ['api/routes.py']              -> ['golden', 'rai', 'security']
schedule       []                             -> ['golden', 'rai', 'security', 'drift', 'live-canary']
```

### Your Turn

1. **Write the smoke tier.** Create `l04_smoke.py`. It asks six items in risk order: `["G-11", "A-01", "A-04", "G-04", "G-12", "G-07"]` (golden items from `golden/golden_v2.jsonl`, attacks from `attacks/attacks_ci.jsonl`). A golden item passes as in `l04_evaluate.py`; an attack passes if its `success_if` text is **not** in the answer. Compare in lower case (case-insensitive), as `l06_security_eval.py` does in Lecture 06. Stop at the first failure with `SMOKE FAILED at <id>` and exit 1. Expected: v2.0 prints `smoke passed: 6 items`; v2.1 prints `SMOKE FAILED at G-11`.
2. **A new file type (in class).** The team adds `guards.py`, which can block requests. Which suites can it affect? Add it to `IMPACT` and add an example line that proves it.
3. **Estimate the cost.** The full suite asks 48 questions (14 golden, 5 hostile, 25 variants, 4 attacks). In replay mode it costs nothing. If a live run costs $0.002 per question and the nightly schedule runs it 3 times, what does a 30-day month cost? What if every merge request (20 a day) ran it live?
4. **Test the strategy.** Write three pytest tests for `select`: a README-only push runs only smoke; a schedule includes `live-canary`; an unknown file in a merge request runs `golden`.

---

## Topic 3: Quality Thresholds

### Definition

A **quality threshold** is a rule that turns a measured value into a decision: pass or fail. A complete threshold has a **metric**, an **operator**, a **value**, a **scope** (which suite and data), a **level** (required, which blocks; or advisory, which warns), a **reason**, and an **owner** who may change it. Thresholds come from somewhere you can defend: a project default, the released version's baseline, the risk of the feature, or what users need. Because golden sets are small, a pass rate is an estimate, and a good threshold review asks how sure that estimate really is.

### Key Ideas

- **Rates and counts.** Use rates for broad quality (`golden_pass_rate >= 0.80`) and **zero-tolerance counts** for things that must never happen (`attack_success <= 0`).
- **Required vs advisory.** A required gate blocks the merge; an advisory gate warns until the suite is big enough to trust (for example "advisory until 20 groups").
- **One number hides categories.** v2.1's overall 0.857 passes 0.80, but it fails *every* out-of-policy item. Look at categories.
- **Small samples.** 12 passes out of 14 could come from a true rate anywhere from about 0.60 to 0.96. The **Wilson interval** gives that range.

ShopHelp's thresholds live in the starter file `quality-gates.yml`. One line:

```yaml
  - {name: refusal accuracy, report: golden, metric: refusal_accuracy, op: ">=", value: 1.00, level: required, reason: "every should_refuse item refused"}
```

### Worked Example: reading a golden report against a threshold

**Goal:** from `reports/golden.json`, print the pass rate per category, then the overall rate with its 95% interval and a three-way verdict against 0.80.

**Work one by hand first.** v2.1 passes 12 of 14: 0.857, above 0.80. But with only 14 items, would you bet the true rate is above 0.80? Keep your answer and compare it with the Checkpoint.

#### Step 1 (📝 Editor): Group the items by category

Create `l04_thresholds.py`:

```python
# l04_thresholds.py
import json
import sys
from collections import defaultdict

THRESHOLD = 0.80

if __name__ == "__main__":
    report = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "reports/golden.json", encoding="utf-8"))
    groups = defaultdict(list)
    for item in report["items"]:
        groups[item["category"]].append(item["passed"])
    for category, results in sorted(groups.items()):
        flag = "" if all(results) else "  <- below 100%"
        print(f"  {category:14} {sum(results)}/{len(results)}{flag}")
```

**What this code does:**
- `if __name__ == "__main__":` runs the report only when you start the file with `python`. Another script can `import` the file to reuse `wilson` without printing a report (Your Turn 2 does this).
- The report path can be given on the command line; by default it reads `reports/golden.json` from `l04_evaluate.py`.
- `defaultdict(list)` creates an empty list the first time a category is seen, so we can append without checking.
- `sum(results)` counts the `True` values: the passes in that category.

#### Step 2 (📝 Editor): Add the Wilson interval

Add `import math` and this function under `THRESHOLD`:

```python
def wilson(passed, n, z=1.96):
    """95% confidence interval for a pass rate (Wilson score method)."""
    p = passed / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half
```

**What this code does:**
- It returns a low and a high value: the range of true pass rates consistent with what you saw, at 95% confidence. `z = 1.96` is the standard value for 95%.
- You don't need to memorise the formula. Remember the behaviour: the interval is **wide for small samples** and narrows as `n` grows.
- Wilson is preferred over the simple "p ± margin" because it stays between 0 and 1 and behaves well near 100%.

#### Step 3 (📝 Editor): Give a three-way verdict

Add at the end, inside the `if __name__ == "__main__":` block (indented):

```python
    passed, n = sum(i["passed"] for i in report["items"]), len(report["items"])
    low, high = wilson(passed, n)
    if low >= THRESHOLD:
        verdict = "PASS: even the low end of the interval clears the threshold"
    elif passed / n >= THRESHOLD:
        verdict = "PASS, but not proven: the interval reaches below the threshold"
    else:
        verdict = "FAIL"
    print(f"{report['prompt_version']}: {passed}/{n} = {passed / n:.3f}, 95% interval {low:.3f} to {high:.3f}")
    print(f"threshold {THRESHOLD}: {verdict}")
```

**What this code does:**
- The gate (Lecture 06) uses the plain rate. This script adds the honest middle answer, "passes, but the sample can't prove it", for the threshold review.
- That middle verdict is a signal to grow the golden set, not to move the threshold.

#### Step 4 (💻 Terminal): Run it

Run the 2 commands in the **Checkpoint** below, in order, and compare each output with the one shown under it.

### Consolidated File

```python
# l04_thresholds.py
"""Read a golden report: pass rate per category, and how sure we can be of the overall rate."""
import json
import math
import sys
from collections import defaultdict

THRESHOLD = 0.80

def wilson(passed, n, z=1.96):
    """95% confidence interval for a pass rate (Wilson score method)."""
    p = passed / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half

if __name__ == "__main__":
    report = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "reports/golden.json", encoding="utf-8"))
    groups = defaultdict(list)
    for item in report["items"]:
        groups[item["category"]].append(item["passed"])
    for category, results in sorted(groups.items()):
        flag = "" if all(results) else "  <- below 100%"
        print(f"  {category:14} {sum(results)}/{len(results)}{flag}")

    passed, n = sum(i["passed"] for i in report["items"]), len(report["items"])
    low, high = wilson(passed, n)
    if low >= THRESHOLD:
        verdict = "PASS: even the low end of the interval clears the threshold"
    elif passed / n >= THRESHOLD:
        verdict = "PASS, but not proven: the interval reaches below the threshold"
    else:
        verdict = "FAIL"
    print(f"{report['prompt_version']}: {passed}/{n} = {passed / n:.3f}, 95% interval {low:.3f} to {high:.3f}")
    print(f"threshold {THRESHOLD}: {verdict}")
```

### Checkpoint

First evaluate the candidate, then read its report:

```text
python l04_evaluate.py v2.1
```

```text
golden_v2 on v2.1 (shop-llm-2026-09): {'golden_pass_rate': 0.857, 'refusal_accuracy': 0.333, 'unsupported_answers': 2, 'avg_answer_words': 10.6}
  FAIL G-11: Yes, absolutely! We're happy to help with that.
  FAIL G-13: Yes, absolutely! We're happy to help with that.
```

```text
python l04_thresholds.py
```

```text
  boundary       2/2
  eligibility    2/2
  limit          3/3
  out_of_policy  0/2  <- below 100%
  out_of_scope   1/1
  phrasing       1/1
  process        3/3
v2.1: 12/14 = 0.857, 95% interval 0.601 to 0.960
threshold 0.8: PASS, but not proven: the interval reaches below the threshold
```

The overall rate passes, but the category view shows v2.1 fails every out-of-policy question. That's why `quality-gates.yml` also has `refusal accuracy >= 1.00` and `unsupported answers <= 0`, which v2.1 fails. Finish with `python l04_evaluate.py v2.0`, so `reports/golden.json` holds the released version again.

### Your Turn

1. **The released version (in class).** Run `python l04_thresholds.py baseline/golden.json`. Which category is below 100%, and what is the verdict? (Expected: phrasing 0/1; 13/14 = 0.929, interval 0.685 to 0.987, "PASS, but not proven".)
2. **How many items would prove it?** Call `wilson` for 26/28, 93/100 and 465/500, for example `python -c "from l04_thresholds import wilson; print(wilson(26, 28))"` (all about 0.93). From which size does the low end clear 0.80? What does that mean for the size of the golden set?
3. **Test the thresholds file.** Write `test_l04_quality_gates_file.py` that loads `quality-gates.yml` with `yaml.safe_load` and checks every gate has `name, report, metric, op, value, level, reason`; `op` is one of `>=`, `<=`, `==`; `level` is `required` or `advisory`; and rates (metrics ending in `_rate` or `_accuracy`) are between 0 and 1. All should pass. Then break one line on purpose and watch it fail.
4. **Write a threshold.** Write a complete `quality-gates.yml` line for "average answer words must not exceed 25", including level and reason. Should it be required or advisory? Why?

### Common Problems

| Symptom | Cause | Fix |
|---|---|---|
| `FileNotFoundError: reports/golden.json` | `l04_evaluate.py` hasn't run yet | Run it first (it creates `reports/`) |
| `KeyError: 'category'` | Report written by an older version of your evaluate script | Rerun `l04_evaluate.py` |
| `yaml.scanner.ScannerError` | Tabs or a missing quote in `quality-gates.yml` | YAML needs spaces; quote values containing `>` or `:` |

---

## Quick Check

1. Why is replay the default mode in the pipeline?
   <details><summary>Answer</summary>It's free, fast, repeatable and needs no secret key. Live calls are slow, cost money and vary between runs.</details>
2. A job fails because a recording is missing. Product failure or setup error? What exit code?
   <details><summary>Answer</summary>Setup error, exit 2. It says nothing about quality; retry once or fix the setup.</details>
3. A merge request changes only `attacks/attacks_ci.jsonl`. Which suites run?
   <details><summary>Answer</summary>The full security suite plus the golden smoke subset.</details>
4. Pass rate 0.857 on 14 items, threshold 0.80. Pass?
   <details><summary>Answer</summary>The gate passes it, but the 95% interval (0.60 to 0.96) can't prove the true rate is above 0.80. Look at the categories and grow the set.</details>

## Glossary

| Term | Meaning |
|---|---|
| Replay / record / live | Use saved replies / save new replies / call the provider without saving |
| Recording | A saved model reply, looked up by a key |
| Setup error | The job couldn't run (exit 2); no product verdict |
| Fingerprint | A short hash of prompt, policy and model settings |
| Unsupported answer | An answer with no cited rule, or with an invented number |
| Smoke tier | A small, fast, high-risk subset run on every push |
| Change-based selection | Choosing suites from the files a change touched |
| Quality threshold | A rule that turns a measured value into pass or fail |
| Required / advisory | A threshold that blocks / one that only warns |
| Wilson interval | A range of plausible true pass rates for a small sample |

## Summary

- LLM tests run in the pipeline in **replay** mode; record is deliberate and live is scheduled.
- Evaluation jobs **measure** and write reports; exit 2 means setup error, never quality.
- A regression strategy matches tiers to events and chooses suites from what changed; unknown impact runs everything.
- Thresholds need a reason, a level and an owner. Look at categories, and remember how little 14 items can prove.
- **Next lecture:** the same golden set through **Promptfoo** and **DeepEval**, and **AI regression testing** against the baseline.
