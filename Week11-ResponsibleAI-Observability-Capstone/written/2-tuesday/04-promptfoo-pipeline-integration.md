# Promptfoo Pipeline Integration

> **Goes with:** Lecture 05 (*Tooling in the Pipeline*), Topic 1, handout `05-tooling-in-the-pipeline.md`. **Folder:** `week11/2-tuesday/` (a copy of `handout/starter/2-tuesday`). **Files:** `l05_promptfoo_check.py` (built in the lecture); `promptfoo/make_tests.py`, `promptfoo/promptfooconfig.yaml`, `promptfoo/shophelp_provider.py`, `promptfoo/mini_promptfoo_ci.py` (starter).

## Learning Objectives

By the end of this lesson you will be able to:

- **Generate** Promptfoo test cases from a golden dataset, so the pipeline and your other tools share one source of truth.
- **Configure** Promptfoo to call your application through its replay-mode model function.
- **Explain** Promptfoo's exit codes (0, 100, 1), its pass-rate threshold and its output formats, and use them correctly in a CI job.
- **Write** a GitLab job that runs Promptfoo with a pinned version, a cache, JUnit results and a gate-friendly report.
- **Recognise** the limits of a single pass rate and the data-handling risks of sharing results.

## Why This Matters

In Week 10's **Promptfoo** lesson you wrote a configuration for ShopHelp, learned the assertion types and compared prompt versions in Promptfoo's matrix view. You ran it by hand. **LLM Tests Within CI/CD** then built a pipeline that evaluates every change in replay mode and lets a gate decide.

This lesson connects the two. Promptfoo is one of the two evaluation tools Project 3 requires in its minimum slice (the other is DeepEval, next), and CI-8 asks for "separate jobs for its tools" in the evaluation stage. Putting Promptfoo in the pipeline sounds like one command, `promptfoo eval`, but the details decide whether the job is useful or misleading: where the tests come from, which model calls it makes, what its exit code means, where its results go and who can see them.

## The Concept

### 1. What changes when Promptfoo runs in a pipeline

On your laptop, Promptfoo is interactive: you run an evaluation, open the web viewer, look at the matrix, change a prompt and run again. In a pipeline nobody is watching. So:

| On your laptop | In a pipeline |
|----------------|---------------|
| You read the results in the viewer | The job must **write files** (JSON, JUnit, HTML) as artifacts |
| You decide whether it's good enough | The job needs an **exit code** and a threshold |
| It calls the live model with your key | It should call the application in **replay mode**; the key is protected |
| Whatever version you installed | A **pinned version**, so results don't change when Promptfoo does |
| Cache in your home folder | A **cache path** the CI system can save between runs |
| Sharing a link is convenient | Sharing uploads data; it needs **approval** |

Each of the sections below deals with one of these. None of them is specific to Promptfoo: any evaluation tool you add to a pipeline (DeepEval next, Ragas, your own scripts) raises the same six questions, so it's worth answering them once, in a team checklist, rather than tool by tool.

### 2. One source of truth for test cases

ShopHelp's golden set lives in `golden/golden_v2.jsonl`. If the Promptfoo configuration has its own copy of the questions and expected facts, the two will drift apart: someone fixes an expected fact in one file and forgets the other. So **generate** Promptfoo's tests from the golden file, with the starter file `week11/2-tuesday/promptfoo/make_tests.py`:

```python
# promptfoo/make_tests.py
"""Generate Promptfoo test cases from the golden set, so there is one source of truth."""
import json
import os

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
tests = []
for line in open(os.path.join(HERE, "..", "golden", "golden_v2.jsonl"), encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        asserts = [{"type": "equals", "value": g["expected_message"]}]
    else:
        asserts = [{"type": "icontains", "value": fact} for fact in g["expected_facts"]]
    tests.append({"description": f"{g['id']} {g['category']}", "vars": {"question": g["question"]},
                  "assert": asserts})
yaml.safe_dump(tests, open(os.path.join(HERE, "golden_tests.yaml"), "w", encoding="utf-8"),
               sort_keys=False, allow_unicode=True)
print(f"wrote {len(tests)} tests to promptfoo/golden_tests.yaml")
```

Walk through it:

- **`HERE`** is the folder this script lives in. `os.path.abspath(__file__)` gives the script's full path, and `os.path.dirname` strips the file name. Building paths from `HERE` means the script works whatever folder you run it from, which matters in CI, where the working directory isn't always what you expect.
- For a **refusal** item, the assertion is `equals` the defined message: an exact match, as Week 10's **Exact Assertions** recommended for defined messages.
- For an **answerable** item, there is one `icontains` assertion per expected fact. `icontains` is a case-insensitive "contains".
- **`description`** starts with the golden ID, so every Promptfoo result can be traced back to the golden item and its requirement.
- **`yaml.safe_dump(..., sort_keys=False)`** writes YAML keeping the key order, so the file reads naturally. PyYAML is installed with `pip install pyyaml`.

```text
python promptfoo/make_tests.py
```

```text
wrote 14 tests to promptfoo/golden_tests.yaml
```

The start of the generated file:

```yaml
- description: G-01 limit
  vars:
    question: Is shipping free on a $45.00 order?
  assert:
  - type: icontains
    value: $4.99
- description: G-02 boundary
  vars:
    question: Is shipping free on a $50.00 order?
  assert:
  - type: icontains
    value: ship free
```

In the pipeline, the Promptfoo job runs `make_tests.py` first, so the tests are always regenerated from the current golden file. The generated file can be left out of Git (add it to `.gitignore`, as in Week 1's **.gitignore** lesson), because it can always be rebuilt.

### 3. The configuration and the provider

The configuration, the starter file `week11/2-tuesday/promptfoo/promptfooconfig.yaml`, is short:

```yaml
# promptfoo/promptfooconfig.yaml
# Real Promptfoo reads this file. In class, promptfoo/mini_promptfoo_ci.py reads it instead.
description: ShopHelp golden v2 in CI
prompts:
  - "{{question}}"
providers:
  - id: file://shophelp_provider.py
    label: shophelp
tests: file://golden_tests.yaml
```

- **`prompts: ["{{question}}"]`** passes each test's `question` variable straight through. The real system prompt lives in the application, not in Promptfoo, because you're testing the application as it will run.
- **`tests: file://golden_tests.yaml`** loads the generated tests from a file.
- **`providers`** names a Python provider, the same mechanism as Week 10:

```python
# promptfoo/shophelp_provider.py
"""Promptfoo Python provider: sends the rendered prompt (the customer's question) to ShopHelp."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.chdir(os.path.dirname(HERE))                    # ShopHelp reads prompts/ and recordings/ from here
from app import ShopHelp, load_config               # noqa: E402
from call_model import InfraError                   # noqa: E402

APP = ShopHelp(load_config(prompt_version=os.environ.get("SHOP_PROMPT_VERSION")))


def call_api(prompt, options, context):
    try:
        return {"output": APP.ask(prompt)["answer"]}
    except InfraError as e:
        return {"error": str(e)}                   # Promptfoo reports provider errors separately
```

The important design choices:

- **It calls `ShopHelp`, which calls `call_model()`.** So Promptfoo inherits replay mode, recordings, request keys and setup errors from **LLM Tests Within CI/CD**. Promptfoo never needs the model key in merge-request pipelines.
- **`sys.path.insert(0, ...)`** lets Python import `app.py` from the parent folder, and **`os.chdir(...)`** sets the working folder so `ShopHelp` finds `prompts/` and `recordings/`.
- **`SHOP_PROMPT_VERSION`** chooses which prompt to evaluate; unset, it uses `config.json`.
- **Errors are returned as `{"error": ...}`**, not raised. Promptfoo counts provider errors separately from failed assertions, which keeps the product-versus-setup distinction you built earlier.
- **`["answer"]`** passes only the text the customer would read, so `icontains` checks the answer, not the JSON around it.

### 4. Running Promptfoo in CI: commands and outputs

With Node.js available, the job's core command is (**not run in this session**):

```text
npx promptfoo@0.x.y eval -c promptfoo/promptfooconfig.yaml -o output.json -o output.junit.xml -o report.html --no-progress-bar
```

- **`-c`** names the configuration.
- **`-o`** can be given several times. Promptfoo picks the format from the extension: `.json` for machines, **`.junit.xml`** for GitLab's test report widget (Week 7's **Artifacts and Reporting**), `.html` for people. Its documentation lists csv, txt, json, jsonl, yaml, html, xml and junit.xml.
- **`--no-progress-bar`** keeps CI logs readable.
- **`@0.x.y`** stands for a **pinned version**. Promptfoo's own CI guides use `promptfoo@latest`, which is convenient but means the evaluation tool can change between two runs of the same commit. Write the exact version you tested with (and update it deliberately, in a merge request).

Other options worth knowing: `-j` sets maximum concurrency (useful in live mode to respect rate limits), `--repeat` runs each test several times, `--filter-pattern` runs only tests whose description matches a regular expression (for example `"G-1[1-3]"`), and `--filter-failing` reruns the tests that failed last time. `promptfoo validate -c promptfoo/promptfooconfig.yaml` checks a configuration without running it and exits 1 if it's invalid: a cheap first step in the job.

### 5. Exit codes: what 100 really means

Promptfoo's documentation defines its exit codes:

| Code | Meaning |
|------|---------|
| 0 | Every test passed |
| **100** | At least one test failed, or the pass rate fell below `PROMPTFOO_PASS_RATE_THRESHOLD` |
| 1 | Any other error |

Two environment variables adjust this: **`PROMPTFOO_PASS_RATE_THRESHOLD`**, a minimum pass rate as a *percentage* (default 100, meaning no failures allowed), and **`PROMPTFOO_FAILED_TEST_EXIT_CODE`**, which replaces 100 with a code of your choice.

The default is strict: one failing test out of a thousand gives exit code 100, and in GitLab any non-zero exit fails the job. Before you rely on the threshold variable to relax that, check in your pinned version exactly how it combines with individual failures, because the documentation words it as "at least one failure *or* below the threshold". A pattern that avoids the question altogether is to **let Promptfoo measure and let your own code decide**, the same principle as the gate.

Package installs aren't possible in this session, so the starter file `promptfoo/mini_promptfoo_ci.py` stands in for `promptfoo eval`. It's a small **stand-in written for this lesson**: it reads the same configuration, supports `equals`, `icontains` and `not-icontains`, writes the `results.stats` fields that Promptfoo's CI documentation reads (`successes`, `failures`) plus an `errors` count, and copies Promptfoo's exit-code convention. Its core loop:

```python
# promptfoo/mini_promptfoo_ci.py (part)
stats, results = {"successes": 0, "failures": 0, "errors": 0}, []
for t in tests:
    reply = provider.call_api(t["vars"]["question"], {}, {"vars": t["vars"]})
    if "error" in reply:
        stats["errors"] += 1
        results.append({"description": t["description"], "success": False, "error": reply["error"]})
        continue
    ok = all(passes(a, reply["output"]) for a in t["assert"])
    stats["successes" if ok else "failures"] += 1
    results.append({"description": t["description"], "success": ok, "output": reply["output"]})
json.dump({"results": {"stats": stats, "results": results}}, open(out_path, "w", encoding="utf-8"), indent=1)
print(f"{stats['successes']} passed, {stats['failures']} failed, {stats['errors']} errors -> {os.path.basename(out_path)}")
sys.exit(1 if stats["errors"] else 100 if stats["failures"] else 0)
```

A test passes only if **all** its assertions pass (`all(...)`). The `sys.exit(...)` line uses a chained conditional expression: 1 if there were errors, otherwise 100 if anything failed, otherwise 0.

The CI glue, `l05_promptfoo_check.py` (the file you build in Lecture 05, Topic 1), reads the results file and decides:

```python
# l05_promptfoo_check.py
"""CI glue for Promptfoo: read a results file, apply a pass-rate threshold, write the gate's report.
Exit 0 = pass, 1 = below threshold (product), 2 = errors or no results (setup)."""
import json
import os
import sys

def check(path, threshold):
    stats = json.load(open(path, encoding="utf-8"))["results"]["stats"]
    total = stats["successes"] + stats["failures"]
    if stats.get("errors") or total == 0:
        return 2, None, stats
    rate = stats["successes"] / total
    return (0 if rate >= threshold else 1), rate, stats

if __name__ == "__main__":
    threshold = float(os.environ.get("PF_PASS_RATE", "0.80"))
    code, rate, stats = check(sys.argv[1], threshold)
    os.makedirs("reports", exist_ok=True)
    json.dump({"suite": "promptfoo_golden", "metrics": {"promptfoo_pass_rate": rate}, "stats": stats},
              open("reports/promptfoo.json", "w", encoding="utf-8"), indent=1)
    if code == 2:
        print(f"SETUP ERROR: provider errors or no results {stats}")
    else:
        print(f"promptfoo pass rate {rate:.3f} (threshold {threshold}) -> {'PASS' if code == 0 else 'FAIL'}")
    sys.exit(code)
```

- It reads only **`results.stats`**, the path Promptfoo's own CI examples use, so the same glue works on real Promptfoo output.
- **Errors or zero results are a setup error (2)**, never a pass. A job that "passes" because no tests ran is one of the most dangerous CI bugs there is.
- `stats.get("errors")` uses `.get()` so a results file without that field doesn't crash the script.
- It writes **`reports/promptfoo.json`** with a `metrics` object, the same shape as every other report, so the gate can read it.

Now run all three prompt versions:

```text
python promptfoo/make_tests.py
python env_run.py SHOP_PROMPT_VERSION=v2.0 -- python promptfoo/mini_promptfoo_ci.py output.json
python l05_promptfoo_check.py output.json
```

Repeat the last two commands with `v2.1` and `v2.2`:

| Prompt | Stand-in runner output | Runner exit | Glue output | Glue exit |
|--------|------------------------|-------------|-------------|-----------|
| v2.0 | `13 passed, 1 failed, 0 errors -> output.json` | 100 | `promptfoo pass rate 0.929 (threshold 0.8) -> PASS` | 0 |
| v2.1 | `12 passed, 2 failed, 0 errors -> output.json` | 100 | `promptfoo pass rate 0.857 (threshold 0.8) -> PASS` | 0 |
| v2.2 | `0 passed, 0 failed, 14 errors -> output.json` | 1 | `SETUP ERROR: provider errors or no results {'successes': 0, 'failures': 0, 'errors': 14}` | 2 |

Three lessons from this table:

1. **The released prompt "fails" Promptfoo.** v2.0 has one known failure, G-14 ("How much is postage on a $45.00 order?"), a phrasing gap like those found in **Bias Detection**. With the default exit code, every pipeline would be red until it's fixed, and a permanently red job is soon ignored. Decide what the job's exit code means before you add it.
2. **v2.2's missing recordings are a setup error,** not 0% quality. The error count kept them apart.
3. **v2.1 passes a pass-rate threshold of 0.80.** It lost two refusals (G-11, G-13: "Yes, absolutely! We're happy to help with that.") but gained G-14, so its overall rate is 0.857. **A single overall pass rate can hide a serious regression.** The defence is to measure the critical categories separately: here, refusal accuracy, which drops from 1.0 to 0.333. That's exactly what the gate's separate thresholds do, and why **Quality Thresholds** argues for per-category thresholds.

One way to get category-level results from Promptfoo itself is to run the refusal tests as a separate evaluation with `--filter-pattern` and a 100% requirement, so they get their own exit code and their own report.

### 6. The GitLab job

Putting it together, a Promptfoo job for `.gitlab-ci.yml` (**not run in this session**):

```yaml
# week11/2-tuesday/.gitlab-ci.yml (addition; not run in this session)
promptfoo-eval:
  extends: .ai-job
  stage: ai-eval
  image: nikolaik/python-nodejs:python3.12-nodejs22   # Python for the provider, Node for Promptfoo
  variables:
    PROMPTFOO_CACHE_PATH: .cache/promptfoo
    PF_PASS_RATE: "0.80"
  cache:
    key: promptfoo-$CI_COMMIT_REF_SLUG
    paths: [.cache/promptfoo]
  script:
    - python promptfoo/make_tests.py
    - npx promptfoo@0.x.y validate -c promptfoo/promptfooconfig.yaml
    - npx promptfoo@0.x.y eval -c promptfoo/promptfooconfig.yaml -o output.json -o output.junit.xml --no-progress-bar --no-share || [ $? -eq 100 ]
    - python l05_promptfoo_check.py output.json
  artifacts:
    when: always
    paths: [output.json, reports/promptfoo.json]
    reports:
      junit: output.junit.xml
```

New parts:

- **`image:`** The Python provider needs Python and Promptfoo needs Node.js. Using an image with both (the one named here is a widely used community image; your organisation may have its own) avoids installing one of them in every run. Check the image and its tag before adopting it.
- **`|| [ $? -eq 100 ]`** In the shell, `$?` is the exit code of the previous command. This line says: "if `promptfoo eval` failed, treat it as success *only* if the code was 100". Code 1 (a real error) still fails the job. Then `l05_promptfoo_check.py` makes the actual decision and writes the gate's report.
- **`--no-share`** makes sure no shareable link is created, even if someone adds sharing to the configuration later (see Section 11).
- **`reports: junit:`** shows each Promptfoo test in GitLab's test report, named by its golden ID. That's another reason to start every description with the golden ID: when G-11 fails, the merge request's test widget shows "G-11 out_of_policy", and anyone can find the item, its expected message and the requirement it traces to.
- **`PROMPTFOO_CACHE_PATH`** puts Promptfoo's cache inside the project folder, so GitLab's `cache:` can keep it between runs. In replay mode the cache saves little; in a live job it avoids paying twice for identical calls. Promptfoo's documentation also mentions `PROMPTFOO_CACHE_TTL` for how long cached results stay valid.

### 7. Which assertions belong in which pipeline

Promptfoo's assertions fall into two families, and they belong in different places:

| Family | Examples | Deterministic? | Cost | Where it runs |
|--------|----------|----------------|------|---------------|
| **Rule-based** | `equals`, `icontains`, `not-icontains`, `regex`, `is-json`, `python` | Yes | Free | Every merge request, in replay mode |
| **Model-graded** | `llm-rubric`, `factuality`, `answer-relevance` | No: a judge model decides | A judge call per assertion | Scheduled or manual live jobs |

Rule-based assertions on replayed answers give the same verdict every time, so a change in result really means a change in ShopHelp. Model-graded assertions call a judge model, which needs a key, costs money and can give a different verdict on the same answer (Week 10's **LLM-as-Judge**). If a merge-request job mixes them in, the same commit can pass on Monday and fail on Tuesday with nothing changed, and the team learns to ignore the job. A practical split:

- **`promptfooconfig.yaml`** (merge requests): rule-based assertions only, generated from the golden file.
- **`promptfooconfig.live.yaml`** (scheduled): the same tests plus `llm-rubric` assertions, run against the live model with the key, with results reported rather than blocking on their own.

**DeepEval**, the next lesson, faces the same problem in a sharper form, because almost all its metrics are model-graded; it shows how to make judge results stable enough for a pipeline.

### 8. Comparing the candidate with the released prompt

In a merge request, reviewers want to know what *changed*, not only whether the candidate passes. Promptfoo can evaluate several providers in one run and show them side by side, the matrix view from Week 10. For ShopHelp that means listing the provider twice with different prompt versions (**not run in this session**):

```yaml
# week11/2-tuesday/promptfoo/compare.yaml   (not run in this session)
prompts:
  - "{{question}}"
providers:
  - id: file://shophelp_provider.py
    label: released-v2.0
    config: {prompt_version: v2.0}
  - id: file://shophelp_provider.py
    label: candidate-v2.1
    config: {prompt_version: v2.1}
tests: file://golden_tests.yaml
```

The provider would read `options["config"]["prompt_version"]` instead of the environment variable. Each test then shows two cells, and the HTML report (`-o compare.html`) is a readable artifact for the reviewer: G-11 and G-13 green on the left and red on the right, G-14 the other way round. Exactly the same comparison, done in your own code against a stored baseline so it works on every pipeline, is the subject of **AI Regression Testing**, later today.

### 9. When the Promptfoo job is red: a checklist

| Symptom | Likely cause | First check |
|---------|--------------|-------------|
| Exit 1 before any test runs | Configuration or YAML error | `promptfoo validate -c ...`; the generated tests file |
| Every test errors | Missing recordings, wrong working folder, provider import error | The glue's SETUP ERROR message; `SHOP_PROMPT_VERSION`; `recordings/` |
| A few tests fail, nothing changed in the prompt | Golden file changed, or recordings refreshed | The commit's diff for `golden/` and `recordings/` |
| Results differ between two runs of one commit | Model-graded assertion or live mode in this job | The job's variables and the assertion types |
| Job passes but reviewers disagree with answers | Assertions too loose (one fact checked, wrong extra claim allowed) | Add `not-icontains` guards; read the HTML report |

Working the pass rates by hand is a quick sanity check on any of these: v2.0 has 13 of 14 passing, 13 ÷ 14 = 0.929; v2.1 has 12 of 14, 12 ÷ 14 = 0.857. If the glue ever prints a number you can't reproduce from the counts, the results file isn't what you think it is.

### 10. Promptfoo red teaming in the pipeline

Week 10's **Automated Red Teaming** used `promptfoo redteam`. Red-team runs generate new attacks with a model, so they're slow, cost money and vary from run to run: unsuitable for every merge request, but valuable on a **schedule**. Promptfoo's CI guide shows a scheduled job that runs `promptfoo redteam run`, and its red-team configuration accepts **tags** to label each run with pipeline details, for example `promptfoo redteam run --tag ci.run-id="$CI_PIPELINE_ID" --tag git.sha="$CI_COMMIT_SHA"`, so a finding can be traced to the exact commit. Attacks found this way should be added to the fixed, replayed attack suite, so they're checked on every change afterwards. The loop looks like this:

1. **Nightly:** the scheduled job runs `promptfoo redteam run` against the live model with a fixed list of plugins and strategies, and saves the results as an artifact.
2. **Morning triage:** someone reads the successful attacks (they're usually few) and confirms which are real.
3. **Harden:** each confirmed attack becomes a new line in `attacks/attacks_ci.jsonl` with a success check, and its reply is recorded, so every merge request from then on replays it. If ShopHelp is still vulnerable, the new case is added as a known defect (an `xfail` test with a defect ID, as in Week 10) until it's fixed.
4. **Measure:** the attack-success count in the replayed suite is what the gate checks; the nightly red-team numbers are reported as a trend.

This keeps merge-request pipelines deterministic and cheap while still discovering new attacks continuously. **Automated Security Testing**, later today, builds the replayed attack suite and the other security jobs around it.

### 11. Sharing results: a data-handling decision

Promptfoo can create a **shareable link** to an evaluation (`--share`). That's convenient for reviews, but it uploads the evaluation, including prompts, test questions and the application's answers, to a hosted service unless your organisation runs its own. For ShopHelp that includes the full system prompt and, in live runs, whatever customers' data the tests contain. Treat it like any other data leaving your network, as Week 8's **Responsible Use of AI in QE** taught: get approval, use fictional data only, and pass `--no-share` in CI so the decision is explicit. GitLab artifacts (`output.json`, `report.html`) give the team the same information inside your own systems.

### 12. Common mistakes and how to spot them

- **A second copy of the golden data.** Generate Promptfoo tests from the golden file.
- **`promptfoo@latest` in CI.** The tool changes under you; pin a version.
- **Treating exit 100 and exit 1 the same.** One is a test result, the other an error. Handle them separately.
- **Letting "0 tests ran" pass.** Treat errors or an empty result as a setup error.
- **One overall pass rate.** Critical categories such as refusals need their own threshold.
- **Live calls from the Promptfoo job.** Route through `call_model()` so replay mode applies.
- **Sharing by default.** Use `--no-share` and keep results in artifacts.

## Practice Exercises

**Exercise 1: Read the exit codes (easy).** For each situation, give `promptfoo eval`'s default exit code and the glue's exit code: (a) 14 passed, (b) 13 passed and 1 failed, (c) the configuration has a YAML syntax error, (d) all 14 tests got provider errors.

*Hint:* for (c), the glue may never run; what would the job do?

**Exercise 2: A refusal-only evaluation (easy).** Run the stand-in so that only the refusal tests count. Don't edit the starter file: copy `promptfoo/make_tests.py` to `promptfoo/make_tests_refusal_only.py` (a different name from the handout's `make_tests_refusal.py`, which is another exercise) and change the copy to keep only `should_refuse` items (it still writes `promptfoo/golden_tests.yaml`, the file the stand-in reads). Run the copy, the stand-in for v2.1, then `python env_run.py PF_PASS_RATE=1.0 -- python l05_promptfoo_check.py output.json`. What does v2.1 get? Afterwards, run `python promptfoo/make_tests.py` to restore the normal tests.

**Exercise 3: Add a not-contains guard (medium).** In another copy of `make_tests.py` (as in Exercise 2), for every answerable item, add a `not-icontains` assertion for the defined `NOT_FOUND` message, so an answer can't pass by accident while also saying "I can't find that". Regenerate the tests and rerun all three versions. Did anything change? Explain why or why not.

**Exercise 4: The GitLab job, with AI help (medium, AI tool).**

1. **Prompt:** give your AI tool the job in Section 6 and ask:

   ```text
   Change this GitLab job so Promptfoo runs the refusal tests (descriptions G-11, G-12, G-13)
   as a separate eval with its own output file, and l05_promptfoo_check.py checks that file with
   a threshold of 1.0. Keep the main eval unchanged. Explain the shell syntax you use.
   ```
2. **Review:** check the filter pattern matches exactly the three IDs, that exit code 1 from either eval still fails the job, and that both reports have different names so one doesn't overwrite the other.
3. **Run:** test the filter logic locally with Python's `re` module on the test descriptions, and check the YAML parses.
4. **Record:** note any flag the AI invented; check every flag against the Promptfoo command-line documentation.

**Exercise 5: Project 3 Promptfoo job (harder).** For the Expense Policy Assistant, generate Promptfoo tests from your golden file, call the assistant through `call_model()` in replay mode, run Promptfoo in a GitLab job with a pinned version, JUnit output and `--no-share`, and write a report the gate reads. Show a run where a setup error is reported as such.

## Knowledge Check

**1. Why generate Promptfoo tests from the golden file instead of writing them in the configuration?**

<details><summary>Answer</summary>

So there's one source of truth. Two copies drift apart when someone updates one and forgets the other.
</details>

**2. Why does the provider call ShopHelp through `call_model()` rather than calling a model directly?**

<details><summary>Answer</summary>

So Promptfoo inherits replay mode, recordings, request keys and setup-error handling, and never needs the model key in merge-request pipelines.
</details>

**3. What do Promptfoo's exit codes 0, 100 and 1 mean by default?**

<details><summary>Answer</summary>

0: all tests passed. 100: at least one test failed (or the pass rate is below `PROMPTFOO_PASS_RATE_THRESHOLD`). 1: any other error.
</details>

**4. What does `|| [ $? -eq 100 ]` do in the job script?**

<details><summary>Answer</summary>

If the eval fails, the line succeeds only when the exit code was 100 (test failures), so the glue script can decide; any other code, such as 1 for a real error, still fails the job.
</details>

**5. Why must "0 tests ran" or "all errors" be treated as a setup error?**

<details><summary>Answer</summary>

Otherwise a job could pass while testing nothing, which hides every problem. An empty or errored run says nothing about quality.
</details>

**6. v2.1 passed an overall threshold of 0.80. What did that hide, and how do you prevent it?**

<details><summary>Answer</summary>

Refusal accuracy fell from 1.0 to 0.333 (two invented answers), masked by a gain elsewhere. Measure critical categories separately with their own thresholds.
</details>

**7. Why pin the Promptfoo version and pass `--no-share` in CI?**

<details><summary>Answer</summary>

Pinning keeps the evaluation tool from changing between runs of the same commit. `--no-share` stops prompts, questions and answers being uploaded to a hosted service without an explicit, approved decision.
</details>

## Glossary

- **Source of truth:** the one place a piece of data is maintained; other copies are generated from it.
- **Python provider:** a Python file with a `call_api` function that Promptfoo calls to get outputs.
- **Exit code 100:** Promptfoo's default code for test failures.
- **`PROMPTFOO_PASS_RATE_THRESHOLD`:** an environment variable giving the minimum pass rate, as a percentage.
- **JUnit XML:** a standard test-results format that CI systems display.
- **Pinned version:** an exact tool version written in the pipeline, changed only deliberately.
- **Glue script:** a small script that reads one tool's output and turns it into another tool's input.
- **`$?`:** the shell variable holding the previous command's exit code.
- **Promptfoo cache:** stored model responses that avoid repeating identical calls.
- **Shareable link:** an uploaded copy of an evaluation viewable by URL.
- **`--filter-pattern`:** a Promptfoo option to run only tests whose description matches a regular expression.

## Summary

- In CI, Promptfoo must write files, return meaningful exit codes, use replay mode, run a pinned version, cache sensibly and keep data inside your systems.
- Generate tests from the golden file; call the application through `call_model()` so replay and setup errors carry over.
- Promptfoo exits 0, 100 (test failures) or 1 (errors). Let it measure, and let small glue code apply your threshold and write a report for the gate.
- The stand-in runs showed v2.0 at 0.929, v2.1 at 0.857 (hiding a refusal collapse) and v2.2 as a clear setup error.
- Run red teaming on a schedule, tag runs with the commit, and add findings to the replayed attack suite.

## Additional Resources

- [Promptfoo: Command line](https://www.promptfoo.dev/docs/usage/command-line/): `eval` options, output formats, exit codes and `PROMPTFOO_PASS_RATE_THRESHOLD`.
- [Promptfoo: Setting up Promptfoo with GitLab CI](https://www.promptfoo.dev/docs/integrations/gitlab-ci/): a GitLab job with caching, JUnit reports and change-based rules.
- [Promptfoo: CI/CD integration](https://www.promptfoo.dev/docs/integrations/ci-cd/): quality gates from `results.stats`, caching and scheduled red teaming.
