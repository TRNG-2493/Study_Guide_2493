# Week 9 · Day 4 — Multi-Agent CI/CD

> - **Module:** Agentic Quality Engineering
> - **Builds on:** W7 (GitLab CI/CD: stages, jobs, artifacts, reporting, secrets) · W9 D1 (chains, error classes, retries) · W9 D2 (test design and Playwright agents) · W9 D3 (API agents) · W2 (XML files)
> - **Sets up:** Project 3 (AI-Augmented QE Framework)
> - **Deferred to:** W11 (LLM tests in CI/CD, quality thresholds, automated gating rules, Promptfoo/DeepEval integration)

---

## Learning objectives

By the end of this reading you will be able to:

1. Integrate agent chains into a GitLab CI/CD pipeline as ordinary jobs.
2. Run agent chains only when relevant requirements or agent files change.
3. Execute agent-generated Playwright and API tests automatically in the pipeline.
4. Handle pipeline failures differently depending on where and why they happened.
5. Consolidate validation results from agents and test runs into one summary.
6. Produce agent-generated reports without letting the model decide pass/fail.

---

## Overview

Until now you have run agents from your laptop, one command at a time. Today they move into a **CI/CD pipeline** that runs them automatically: unit tests first, then the agents, then the generated tests against the shop, then one report for the whole team.

```mermaid
flowchart LR
    MR[Merge request<br/>or Run pipeline] --> V[validate<br/>agent unit tests]
    V --> G[generate<br/>agents on changed stories]
    G --> T1[test: UI<br/>Playwright]
    G --> T2[test: API]
    T1 --> R[report<br/>consolidated summary]
    T2 --> R
```

Nothing about the agents themselves changes. A pipeline job is just a script. What changes is the **environment**: no human watching, a different model with its key in a CI variable, failures that must be classified, and results the whole team must be able to read.

You run the same pipeline in two places:

| | On your laptop | On GitLab |
|---|---|---|
| Started by | `python run_pipeline.py` | a merge request, or the **Run pipeline** button |
| Model | Claude Code (your login), or `--fake` | Gemini, with your free key (`LLM_PROVIDER=gemini`) |
| Test environment | a QA Shop started by the script | a QA Shop started inside each test job |

No new bugs today: the pipeline finds all four planted bugs from Tuesday and Wednesday on its own, every time it runs.

You work in **`week-09/starter/day-4`**. Monday's to Wednesday's work is in it, finished. The **six files you write** are already there, each holding a single `TODO` line. For each step, open the file the step names and **replace everything in it** with the code from the step's collapsible block (click ▶ to open it).

```text
day-4/
├── pipeline/
│   ├── changes.py                   step 3     YOU WRITE: what to run, from what changed
│   ├── generate.py                  step 4     YOU WRITE: the generate job, with exit codes
│   ├── consolidate.py               step 5     YOU WRITE: every result in one summary
│   ├── report.py                    step 6     YOU WRITE: the report; the model only narrates
│   └── shop.py                      provided   the QA Shop as the test environment
├── tests/unit/test_pipeline.py      step 7     YOU WRITE: tests for the pipeline code
├── .gitlab-ci.yml                   step 8     YOU WRITE: the GitLab pipeline
├── run_pipeline.py                  provided   the same four stages on your laptop
├── requirements.txt                 provided   what the GitLab jobs install
├── reports/, generated/, ...        output     written by the pipeline
└── chain/, agents/, api/, ...       provided   Monday to Wednesday, finished
```

The finished folder is [`starter/solutions/day-4/`](starter/solutions/day-4/). Every file there is identical to the code on this page.

---

## Why it matters

- **Agents only add value if they run consistently.** A chain that someone remembers to run "sometimes" falls out of date.
- **Pipelines need clear failure signals.** "The model was slow," "the model returned bad JSON," and "the checkout accepts expired codes" are three very different events. Treating them the same causes either noise or missed bugs.
- **Teams read reports, not logs.** A consolidated summary on the merge request is what makes agent output useful to developers and leads.

---

## Get ready

**Step 1 · Get today's folder.** Update your course folder (`git pull`), then copy `day-4`, the updated `shared/` and the `.gitignore` file into your workspace. In PowerShell, from the course folder:

```powershell
Copy-Item -Recurse -Force week-09\starter\shared $HOME\qa-course\week-09
Copy-Item -Recurse week-09\starter\day-4 $HOME\qa-course\week-09
Copy-Item week-09\starter\.gitignore $HOME\qa-course\week-09
cd $HOME\qa-course\week-09\day-4
```

macOS / Linux / Git Bash: `cp -r week-09/starter/shared week-09/starter/day-4 week-09/starter/.gitignore ~/qa-course/week-09/ && cd ~/qa-course/week-09/day-4`

**Step 2 · Check your progress.** With your virtual environment active, from inside `day-4`:

```text
python check_progress.py
```

It lists your six steps and names the next one. Run it after each step.

**For section 7** you need your GitLab account and the Gemini API key from [00-setup](../00-setup/README.md) (step 7).

---

## 1. Integrating agents into CI/CD

Agents fit the stage model from Week 7:

| Stage | Job | What it does | Model calls? |
|---|---|---|---|
| `validate` | `agent-unit-tests` | pytest on agents, validators, chain and pipeline code (fake model, mocked APIs) | No |
| `generate` | `generate-tests` | Run the agents; write validated output to `generated/` and `tests/generated/` | Yes |
| `test` | `ui-tests`, `api-tests` | Run hand-written and generated tests against the test environment | No |
| `report` | `qa-report` | Consolidate all results into one summary | Optional (narrative only) |

**Integration rules**

- **Unit tests come first.** If the agent code is broken, don't spend money on model calls.
- **Secrets** (the model's API key, test-environment tokens) live in **masked CI/CD variables**, never in the repository (Week 7).
- **Generated output is an artifact.** It can be downloaded, reviewed, and traced to the pipeline that produced it.
- **Pin versions** of Python packages, and keep prompts and templates in the repository. A pipeline run should be reproducible from the commit.

You'll write the GitLab file last (section 7). First you build the code its jobs run, and check every stage on your laptop with `run_pipeline.py`. It runs the four stages with the same commands as the GitLab jobs, and stops or carries on the way GitLab would:

<details>
<summary><b>Provided</b> · <code>run_pipeline.py</code> · already in your starter: open it and read</summary>

```python
"""Provided: the GitLab pipeline's four stages, run on your laptop. (Section 1.)

    python run_pipeline.py --fake             every stage, with the scripted fake model
    python run_pipeline.py                    the same with the live model (Claude Code)
    python run_pipeline.py --fake --no-bugs   against the shop with every planted bug fixed
    python run_pipeline.py --fake --skip-generate   test the files already in generated/

Each stage runs the same command as its job in .gitlab-ci.yml, as a separate
process, and the pipeline stops or carries on the way GitLab would.
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

from pipeline.shop import running_shop

parser = argparse.ArgumentParser(description="Run the QA pipeline locally")
parser.add_argument("--fake", action="store_true", help="use the scripted fake model")
parser.add_argument("--no-bugs", action="store_true", help="test the shop with every planted bug fixed")
parser.add_argument("--skip-generate", action="store_true", help="skip the generate stage")
args = parser.parse_args()
FAKE = ["--fake"] if args.fake else []


def job(name: str, command: list[str], env: dict | None = None) -> int:
    print(f"\n=== {name}: {' '.join(command)}", flush=True)
    started = time.monotonic()
    code = subprocess.run([sys.executable, *command], env={**os.environ, **(env or {})}).returncode
    print(f"=== {name}: exit code {code} ({time.monotonic() - started:.0f}s)", flush=True)
    return code


for step, path in [(3, "pipeline/changes.py"), (4, "pipeline/generate.py"),
                   (5, "pipeline/consolidate.py"), (6, "pipeline/report.py")]:
    if "TODO" + "(step" in open(path, encoding="utf-8").read():
        sys.exit(f"Step {step} is not done yet: paste the code into {path} (python check_progress.py).")

shutil.rmtree("reports", ignore_errors=True)
os.makedirs("reports")
results = {}

# Stage 1: validate. Broken agent code: stop before spending any model calls.
results["agent-unit-tests"] = job("agent-unit-tests", ["-m", "pytest", "tests/unit", "-q",
                                                       "--junitxml=reports/unit.xml"])
if results["agent-unit-tests"] != 0:
    sys.exit("Pipeline stopped: the unit tests failed. Fix the code first.")

# Stage 2: generate. Exit code 3 = an agent stayed invalid: allowed to fail, reported. 2 = model unreachable.
if not args.skip_generate:
    results["generate-tests"] = code = job("generate-tests", ["-m", "pipeline.generate", *FAKE])
    if code == 3:
        print("    allowed to fail (exit code 3): the report lists the stories")
    elif code != 0:
        sys.exit(f"Pipeline stopped: generate-tests failed with exit code {code}.")

# Stage 3: test, against a QA Shop that plays the test environment.
with running_shop(bugs=not args.no_bugs) as shop:
    print(f"\nQA Shop (the test environment) at {shop}, {'bugs fixed' if args.no_bugs else 'with the planted bugs'}")
    results["ui-tests"] = job("ui-tests", ["-m", "pytest", "tests/ui", "tests/generated", "-q",
                                           "--base-url", shop, "--junitxml=reports/ui.xml", "--tb=no"])
    results["api-tests"] = job("api-tests", ["-m", "pytest", "tests/api", "-q",
                                             "--junitxml=reports/api.xml", "--tb=no"],
                               env={"API_BASE_URL": shop + "/api"})

# Stage 4: report. Always runs.
job("qa-report", ["-m", "pipeline.consolidate"], env={"PYTHONIOENCODING": "utf-8"})
job("qa-report", ["-m", "pipeline.report", *FAKE], env={"PYTHONIOENCODING": "utf-8"})

print("\nPipeline result (from exit codes, never from the model):")
for name, code in results.items():
    print(f"  {name:<17} {'passed' if code == 0 else 'allowed to fail' if (name, code) == ('generate-tests', 3) else 'FAILED'}")
failed = any(code != 0 and (name, code) != ("generate-tests", 3) for name, code in results.items())
print(f"  => {'FAILED' if failed else 'passed'}. Read reports/summary.md")
sys.exit(1 if failed else 0)
```

</details>

---

## 2. Run agents only when something changed

Model calls cost time and money, so the generate job should run the agents only for what a merge request changed:

- **Pipeline level:** the job's `rules: changes` (section 7) skips it unless files under `data/` or `agents/` changed.
- **Story level:** inside the job, `pipeline/changes.py` decides which stories to regenerate.

| Change in the merge request | Run |
|---|---|
| Story rows in `data/jira_export.csv` | The agents for those stories only |
| `data/api.json` | The API request plan |
| Agent instructions, templates, schemas, or `data/pages.json` | **Every** story: a regression run |
| Application code only | No generation: the existing tests run |

The third row matters: changing a prompt is a code change, so it needs a regression run just like any other change.

**Step 3 · Write `pipeline/changes.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `git`, `data/jira_export.csv` · *Used by:* `pipeline/generate.py`, `tests/unit/test_pipeline.py`

<details>
<summary><b>Step 3</b> · <code>pipeline/changes.py</code> · complete file to paste</summary>

```python
"""Section 2: decide what the generate job should run, from the files a merge request changed.

    python -m pipeline.changes --demo     # what runs for a few example changes (no git needed)
"""
import csv
import io
import os
import pathlib
import subprocess
import sys

CSV, PAGES, API = "data/jira_export.csv", "data/pages.json", "data/api.json"


def changed_files(base: str) -> list[str]:
    """Paths changed between the merge request's base commit and HEAD (git diff)."""
    return subprocess.run(["git", "diff", "--name-only", base, "HEAD"],
                          capture_output=True, text=True, check=True).stdout.split()


def old_version(base: str, path: str) -> str:
    """A file's content at the base commit ('' if it did not exist yet)."""
    # "<commit>:./path" means path relative to this folder, wherever the repository root is.
    result = subprocess.run(["git", "show", f"{base}:./{path}"], capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else ""


def changed_stories(old_csv: str, new_csv: str) -> list[str]:
    """Stories that are new, or whose row in the Jira export changed."""
    old = {row["Issue key"]: row for row in csv.DictReader(io.StringIO(old_csv))}
    return sorted(row["Issue key"] for row in csv.DictReader(io.StringIO(new_csv))
                  if old.get(row["Issue key"]) != row)


def inside(path: str, folder: str) -> bool:
    """Is day-4/agents/x.py (or agents/x.py) inside agents/?"""
    parts = pathlib.PurePosixPath(path).parts
    return folder in parts


def what_to_run(changed: list[str], old_csv: str, new_csv: str) -> dict:
    """The stories to regenerate, whether to re-plan the API tests, and why."""
    all_stories = changed_stories("", new_csv)
    if any(inside(p, "agents") or p.endswith(PAGES) for p in changed):
        return {"stories": all_stories, "api": True,
                "why": "agent instructions, templates or page context changed: regression run on every story"}
    stories = changed_stories(old_csv, new_csv) if any(p.endswith(CSV) for p in changed) else []
    api = any(p.endswith(API) for p in changed)
    why = (f"changed stories: {', '.join(stories)}" if stories else "no story changed") + \
          ("; API story changed" if api else "")
    return {"stories": stories, "api": api, "why": why}


def plan_for_this_run() -> dict:
    """In a merge request pipeline, look at the diff. Anywhere else (your laptop, Run pipeline), run everything."""
    new_csv = pathlib.Path(CSV).read_text(encoding="utf-8")
    base = os.getenv("CI_MERGE_REQUEST_DIFF_BASE_SHA")
    if not base:
        return {"stories": changed_stories("", new_csv), "api": True,
                "why": "not a merge request pipeline: run everything"}
    return what_to_run(changed_files(base), old_version(base, CSV), new_csv)


if __name__ == "__main__":
    if "--demo" not in sys.argv:
        print(plan_for_this_run())
        sys.exit()
    new = pathlib.Path(CSV).read_text(encoding="utf-8")
    old = new.replace("A valid discount code reduces the order total", "A valid code works")
    examples = [["README.md"], ["day-4/data/jira_export.csv"], ["day-4/data/api.json"],
                ["day-4/agents/playwright_script/instructions.md"]]
    for changed in examples:
        print(f"{', '.join(changed):<48} -> {what_to_run(changed, old, new)}")
```

</details>

**What it does**

- Decides what the generate job should run, from the files a merge request changed.
- An edited story regenerates only that story. An edited agent (a prompt change) regenerates every story. No merge request (your laptop, Run pipeline) means everything.

**Key lines**

- `["git", "diff", "--name-only", base, "HEAD"]`: asks git for the list of changed files.
- `changed_stories(old_csv, new_csv)`: compares the Jira export before and after, row by row.
- `CI_MERGE_REQUEST_DIFF_BASE_SHA`: GitLab's variable for the merge request's base commit; missing means "run everything".

`git diff --name-only` lists the files a merge request changed. `CI_MERGE_REQUEST_DIFF_BASE_SHA` is a GitLab predefined variable in merge request pipelines: the commit the merge request is compared against. On your laptop, or after **Run pipeline**, there is no base, so everything runs.

**Run it.** `--demo` shows what runs for a few example changes, with SHOP-12's first criterion edited. No git needed:

```text
$ python -m pipeline.changes --demo
README.md                                        -> {'stories': [], 'api': False, 'why': 'no story changed'}
day-4/data/jira_export.csv                       -> {'stories': ['SHOP-12'], 'api': False, 'why': 'changed stories: SHOP-12'}
day-4/data/api.json                              -> {'stories': [], 'api': True, 'why': 'no story changed; API story changed'}
day-4/agents/playwright_script/instructions.md   -> {'stories': ['SHOP-12', 'SHOP-15', 'SHOP-21', 'SHOP-7', 'SHOP-9'], 'api': True, 'why': 'agent instructions, templates or page context changed: regression run on every story'}
```

---

## 3. Automated Playwright execution

The `ui-tests` job runs Tuesday's tests exactly as `day2.py test-shop` did, with three differences:

- **The browser is installed in the job.** `python -m playwright install --with-deps chromium` downloads the Chromium build that matches the Playwright version in `requirements.txt`, plus its system libraries. (Microsoft also publishes Docker images with the browsers already installed: faster, if you match the image tag to your Playwright version.)
- **The test environment is started in the job.** The job starts the QA Shop in the background, then `python -m pipeline.shop --wait` waits until it answers. In a real project this would be a deployed test environment, and its address would be a CI variable.
- **Evidence is kept.** `--tracing retain-on-failure` keeps a Playwright trace for each failing test only. Download it from the job's artifacts and open it in the Trace Viewer to watch the failure step by step.

`--base-url` points the tests at the test environment. Generated tests contain paths only: Tuesday's static checks reject hard-coded hosts. The `api-tests` job does the same for Wednesday's plan, with `API_BASE_URL`.

---

## 4. Pipeline error handling

On Monday you classified errors inside a chain. In a pipeline, each class gets a **pipeline-level** response:

| Failure | Where it is handled | Pipeline response |
|---|---|---|
| Runner or infrastructure problem | GitLab `retry` | Retry the job automatically |
| Model timeout or rate limit | Python (`call_with_retry`, Monday; the Gemini branch also waits after a 429) | Already retried. If still failing: exit code `2`, the job fails |
| Agent output invalid after retries | Python | Exit code `3`: the job is **allowed to fail**, and the story is flagged in the report |
| Bad input (a story with no criteria) | Python (handoff, Monday) | Recorded as `rejected`. Not a pipeline failure |
| Generated test fails | pytest | The test job fails. Triage: a real bug, or a bad generated test? |
| Bug in agent or pipeline code | pytest / Python | The job fails. Fix the code |

The generate job is Tuesday's `build` and Wednesday's `plan` in one script. It records every story's outcome in `reports/agent_run.json` and ends with an **exit code** GitLab can act on:

**Step 4 · Write `pipeline/generate.py`**: open the file and replace its TODO line with the code below.  
*Uses:* steps 3, Monday's chain, every agent, `pipeline/shop.py` · *Used by:* `run_pipeline.py`, the `generate-tests` job

<details>
<summary><b>Step 4</b> · <code>pipeline/generate.py</code> · complete file to paste</summary>

```python
"""Section 4: the generate job. Runs Tuesday's and Wednesday's agents, records every
story's outcome in reports/agent_run.json, and ends with an exit code CI can act on.

    python -m pipeline.generate          live model (Claude Code here; Gemini in CI)
    python -m pipeline.generate --fake   the scripted fake model
"""
import json
import pathlib
import sys
from functools import partial

import requests

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from agents.api_request import agent as api_agent
from agents.playwright_script import agent as script_agent
from agents.test_data import agent as data_agent
from chain.agents import make_agents
from chain.handoff import handoff
from chain.ingest import load_stories
from chain.mapping import save_test_data, write_generated_test
from chain.retry import call_with_retry
from pipeline.changes import plan_for_this_run
from pipeline.shop import running_shop
from shared.agent_base import AgentOutputError
from shared.llm import LLMError

EXIT_OK, EXIT_MODEL_UNREACHABLE, EXIT_AGENT_INVALID = 0, 2, 3
REPORT = pathlib.Path("reports/agent_run.json")


def wrap(module, llm):
    """An agent with Monday's handoff check and retries."""
    def call(data):
        handoff(data, module.SPEC["input_schema"])
        return call_with_retry(partial(module.run, llm=llm), data)
    return call


def generate_story(story: dict, llm, pages: dict) -> dict:
    """One story through the chain. Returns its entry for agent_run.json."""
    source_id = story["source_id"]
    approved = pathlib.Path(f"data/approved/{source_id}.json")
    analyze, design = make_agents(llm)
    if approved.exists():                                # a person approved a rewrite (Tuesday)
        story = json.loads(approved.read_text())
    else:
        analysis = analyze(story)
        if analysis["status"] == "needs_clarification":
            return {"source_id": source_id, "status": "blocked", "questions": analysis["open_questions"]}
    cases = design(story)
    entry = {"source_id": source_id, "outputs": [],
             "status": "needs_review" if cases["open_questions"] else "ready"}
    info = pages.get(source_id, {})
    if info.get("automation") == "data":
        data = wrap(data_agent, llm)({"source_id": source_id, "fields": info["fields"]})
        entry["outputs"].append(str(save_test_data(data, info["data_name"])))
    elif info.get("automation") == "script":
        ui_cases = [tc for tc in cases["test_cases"] if tc["layer"] == "ui"]
        script = wrap(script_agent, llm)({"source_id": source_id, "page": info["page"], "test_cases": ui_cases})
        entry["outputs"].append(str(write_generated_test(script)))
    return entry


def generate_api_plan(llm) -> dict:
    """Wednesday's API plan, from the spec the shop publishes."""
    source_id, story = next(iter(json.loads(pathlib.Path("data/api.json").read_text()).items()))
    with running_shop() as base:
        spec = requests.get(base + "/api/spec", timeout=10).json()
    data = {"source_id": source_id, "story": story["story"], "spec": spec, "test_data": story["test_data"]}
    plan = wrap(api_agent, llm)(data)
    path = pathlib.Path(f"generated/{source_id}.api_plan.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"source_id": source_id, "spec": spec, **plan}, indent=2) + "\n")
    return {"source_id": source_id, "status": "ready", "outputs": [str(path)]}


def run(llm) -> int:
    plan = plan_for_this_run()
    print(f"What to run: {plan['why']}")
    pages = json.loads(pathlib.Path("data/pages.json").read_text())
    stories = [s for s in load_stories("data/jira_export.csv") if s["source_id"] in plan["stories"]]
    results, exit_code = [], EXIT_OK
    jobs = [(s["source_id"], partial(generate_story, s, llm, pages)) for s in stories]
    if plan["api"]:
        api_id = next(iter(json.loads(pathlib.Path("data/api.json").read_text())))
        jobs.append((api_id, partial(generate_api_plan, llm)))
    for source_id, job in jobs:
        try:
            entry = job()
        except ValueError as err:                         # bad input (Monday): never sent to the model
            entry = {"source_id": source_id, "status": "rejected", "problems": [str(err)]}
        except AgentOutputError as err:                   # still invalid after retries
            entry = {"source_id": source_id, "status": "failed", "problems": err.problems}
            exit_code = EXIT_AGENT_INVALID
        except LLMError as err:                           # still unreachable after retries: stop
            results.append({"source_id": source_id, "status": "failed", "problems": [f"model error: {err}"]})
            exit_code = EXIT_MODEL_UNREACHABLE
            break
        results.append(entry)
        detail = (", ".join(entry.get("outputs", [])) or "; ".join(entry.get("problems", []))
                  or f"{len(entry.get('questions', []))} questions for the product owner")
        print(f"{entry['status']:<13} {source_id:<8} {detail}")
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps({"why": plan["why"], "stories": results}, indent=2) + "\n")
    print(f"Wrote {REPORT}. Exit code {exit_code}")
    return exit_code


if __name__ == "__main__":
    llm = None
    if "--fake" in sys.argv:
        from shared.fake_llm import fake_llm as llm
    sys.exit(run(llm))
```

</details>

**What it does**

- The generate job: runs Tuesday's agents (test data, Playwright scripts) and Wednesday's API plan in one script.
- Writes every story's outcome to `reports/agent_run.json`.
- Ends with an exit code GitLab understands: 0 OK, 2 the model can't be reached, 3 an agent stayed invalid.

**Key lines**

- `except ValueError`: bad input; recorded as `rejected`, not a pipeline failure.
- `except AgentOutputError` sets `EXIT_AGENT_INVALID` (3); `except LLMError` sets `EXIT_MODEL_UNREACHABLE` (2) and stops.
- `REPORT.write_text`: the agent run is saved for the report job, whatever happened.

**Run it:**

```text
$ python -m pipeline.generate --fake
What to run: not a merge request pipeline: run everything
ready         SHOP-12  tests/generated/test_shop_12.py
blocked       SHOP-9   3 questions for the product owner
needs_review  SHOP-15  generated/quantity.data.json
rejected      SHOP-21  Handoff contract broken: ['[] should be non-empty']
ready         SHOP-7   tests/generated/test_shop_7.py
ready         SHOP-30  generated/SHOP-30.api_plan.json
Wrote reports/agent_run.json. Exit code 0
```

Four different outcomes, and exit code `0`: a blocked or rejected story is information for the team, not a broken pipeline.

**Principles**

- **Don't retry test failures blindly** (`retry: when: script_failure`). It hides real bugs and flaky tests. Retries are for infrastructure.
- **Always keep evidence.** `artifacts: when: always` saves outputs, reports and traces even when a job fails.
- **Set timeouts.** A hung model call should not block a pipeline for an hour.
- **Flag, don't hide.** An `allow_failure` job shows a warning in the pipeline, and the report lists exactly which stories failed and why.

> Deciding *which* results should block a merge (quality thresholds and gating rules) is covered in Week 11.

---

## 5. Consolidated validation results

Results arrive from several places: the agent run (`agent_run.json`) and one JUnit XML file per test job. `consolidate.py` merges them into one summary, using the XML parsing you learned in Week 2. Every number in it is computed by code:

**Step 5 · Write `pipeline/consolidate.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `reports/*.xml`, `reports/agent_run.json` · *Used by:* `pipeline/report.py`, the `qa-report` job, `tests/unit/test_pipeline.py`

<details>
<summary><b>Step 5</b> · <code>pipeline/consolidate.py</code> · complete file to paste</summary>

```python
"""Section 5: merge the agent run and every JUnit report into one summary. Plain code, no model.

    python -m pipeline.consolidate            reads reports/, writes reports/summary.json
"""
import json
import pathlib
import sys
import xml.etree.ElementTree as ET


def summarize(reports: pathlib.Path) -> dict:
    summary = {"tests": {}, "failures": [], "agents": {}}
    for xml_file in sorted(reports.glob("*.xml")):
        totals = {"passed": 0, "failed": 0, "skipped": 0}
        for case in ET.parse(xml_file).getroot().iter("testcase"):
            if case.find("failure") is not None or case.find("error") is not None:
                totals["failed"] += 1
                summary["failures"].append(f"{xml_file.stem}: {case.get('name')}")
            elif case.find("skipped") is not None:
                totals["skipped"] += 1
            else:
                totals["passed"] += 1
        summary["tests"][xml_file.stem] = totals

    agent_file = reports / "agent_run.json"
    if agent_file.exists():
        for story in json.loads(agent_file.read_text())["stories"]:
            summary["agents"].setdefault(story["status"], []).append(story["source_id"])
    return summary


if __name__ == "__main__":
    reports = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "reports")
    summary = summarize(reports)
    (reports / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    total = sum(sum(t.values()) for t in summary["tests"].values())
    print(f"Wrote {reports / 'summary.json'}: {total} tests in {len(summary['tests'])} reports, "
          f"{len(summary['failures'])} failing"
          + ("; stories: " + ", ".join(f"{status} {len(ids)}" for status, ids in summary["agents"].items())
             if summary["agents"] else ""))
```

</details>

**What it does**

- Merges every result into one summary: the JUnit report of each test job, plus the agent run.
- Every number in it is counted by code.

**Key lines**

- `ET.parse(xml_file).getroot().iter("testcase")`: reads each test from a JUnit XML file (Week 2 XML).
- `case.find("failure") is not None`: counts failures, and remembers their names.
- `summary["agents"].setdefault(story["status"], [])`: groups stories by outcome.

The test reports are written by the test stage, so you'll see a full summary in the next section. Test names carry TC and API IDs (Tuesday and Wednesday), so every failure in the summary traces back to a test case and its Jira story.

---

## 6. Agent-generated reporting

A model is good at turning structured results into a readable narrative for a merge request. It is **not** allowed to compute the numbers or decide the outcome. So `report.py`:

- builds the **table** from the summary, in code: it is always published.
- asks the model for a few bullet points, from the summary only, and labels them **AI-generated**.
- **checks the narrative cheaply** before publishing it: it must name every failing test. If it doesn't, or the model is unreachable, the report has the table only.

**Step 6 · Write `pipeline/report.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `shared/llm.py`, `reports/summary.json` · *Used by:* `run_pipeline.py`, the `qa-report` job, `tests/unit/test_pipeline.py`

<details>
<summary><b>Step 6</b> · <code>pipeline/report.py</code> · complete file to paste</summary>

```python
"""Section 6: the QA report. Code computes every number; the model may only narrate them.

    python -m pipeline.report            reads reports/summary.json, writes reports/summary.md
    python -m pipeline.report --fake     the narrative from the scripted fake model
"""
import json
import pathlib
import sys

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from shared.llm import LLMError, call_llm

SYSTEM = """ROLE: You are writing a QA summary for a merge request.
RULES:
- Use ONLY the JSON results you are given. Do not add, estimate, or change any numbers.
- Write 3-5 short bullet points: the overall result, every failing test by its exact name,
  and the stories that are blocked or failed.
- Plain text bullets starting with "- ". No headings."""


def table(summary: dict) -> str:
    """The facts, from code: test totals, failures, and what the agents did."""
    lines = ["| Test report | Passed | Failed | Skipped |", "|---|---|---|---|"]
    for name, t in summary["tests"].items():
        lines.append(f"| {name} | {t['passed']} | {t['failed']} | {t['skipped']} |")
    lines += ["", "**Failing tests:** " + (", ".join(f"`{f}`" for f in summary["failures"]) or "none")]
    for status, stories in sorted(summary["agents"].items()):
        lines.append(f"**{status.replace('_', ' ').capitalize()}:** {', '.join(stories)}")
    return "\n".join(lines)


def narrative_problems(text: str, summary: dict) -> list[str]:
    """A cheap check before the narrative is published: it must name every failing test."""
    return [f"does not mention {failure}" for failure in summary["failures"]
            if failure.split(": ", 1)[1] not in text]


def build_report(summary: dict, llm=call_llm) -> str:
    report = ["## QA summary", "", table(summary), ""]
    try:
        narrative = llm("Results:\n" + json.dumps(summary, indent=2), system=SYSTEM)
        problems = narrative_problems(narrative, summary)
    except LLMError as err:
        narrative, problems = "", [f"model error: {err}"]
    if problems:
        report.append(f"_No AI narrative: it failed its check ({'; '.join(problems)})._")
    else:
        report += ["### AI-generated narrative", "_Written by a model from the table above. "
                   "The numbers and the pipeline result come from code._", "", narrative.strip()]
    return "\n".join(report) + "\n"


if __name__ == "__main__":
    llm = call_llm
    if "--fake" in sys.argv:
        from shared.fake_llm import fake_llm as llm
    summary = json.loads(pathlib.Path("reports/summary.json").read_text())
    report = build_report(summary, llm)
    pathlib.Path("reports/summary.md").write_text(report, encoding="utf-8")
    print(report)
```

</details>

**What it does**

- Writes the QA report: a table of numbers built by code, plus a short narrative written by the model.
- The narrative is published only if it names every failing test; otherwise the report has the table alone.

**Key lines**

- `table(summary)`: the facts, always published.
- `llm("Results:\n" + json.dumps(summary, indent=2), system=SYSTEM)`: the model may only describe the summary it is given.
- `narrative_problems(narrative, summary)`: the cheap check before anything AI-written is published.

The pipeline code gets unit tests like any other code: what runs for a change, how reports are merged, and when a narrative is (not) published.

**Step 7 · Write `tests/unit/test_pipeline.py`**: open the file and replace its TODO line with the code below.  
*Uses:* steps 3, 5, 6, `tests/unit/fixtures/sample_reports/` · *Used by:* `pytest`, the `agent-unit-tests` job

<details>
<summary><b>Step 7</b> · <code>tests/unit/test_pipeline.py</code> · complete file to paste</summary>

```python
"""Section 6: unit tests for the pipeline code. No git, no model, no shop."""
import pathlib

from pipeline.changes import changed_stories, what_to_run
from pipeline.consolidate import summarize
from pipeline.report import build_report, narrative_problems

FIXTURES = pathlib.Path(__file__).parent / "fixtures"
OLD = 'Issue key,Summary,Acceptance Criteria\nSHOP-1,Story one,"- a"\nSHOP-2,Story two,"- b"\n'
NEW = 'Issue key,Summary,Acceptance Criteria\nSHOP-1,Story one,"- a, changed"\nSHOP-2,Story two,"- b"\nSHOP-3,New,"- c"\n'


# ---------- what to run ----------
def test_only_new_and_edited_stories_are_regenerated():
    assert changed_stories(OLD, NEW) == ["SHOP-1", "SHOP-3"]


def test_an_agent_change_reruns_every_story():
    plan = what_to_run(["day-4/agents/test_data/instructions.md"], NEW, NEW)
    assert plan["stories"] == ["SHOP-1", "SHOP-2", "SHOP-3"] and plan["api"]


def test_an_app_only_change_generates_nothing():
    assert what_to_run(["shared/shop_app/server.py"], OLD, NEW)["stories"] == []


# ---------- consolidated results ----------
def test_reports_are_merged_into_one_summary():
    summary = summarize(FIXTURES / "sample_reports")
    assert summary["tests"] == {"api": {"passed": 1, "failed": 0, "skipped": 1},
                                "ui": {"passed": 2, "failed": 1, "skipped": 0}}
    assert summary["failures"] == ["ui: test_tc_002_expired_code"]
    assert summary["agents"] == {"ready": ["SHOP-12"], "blocked": ["SHOP-9"], "failed": ["SHOP-15"]}


# ---------- the report ----------
SUMMARY = {"tests": {"ui": {"passed": 2, "failed": 1, "skipped": 0}},
           "failures": ["ui: test_tc_002_expired_code"], "agents": {"blocked": ["SHOP-9"]}}


def test_a_narrative_that_skips_a_failure_is_not_published():
    vague = lambda prompt, system=None: "- Mostly fine, a few small issues."   # noqa: E731
    report = build_report(SUMMARY, llm=vague)
    assert "No AI narrative" in report and "Mostly fine" not in report
    assert "`ui: test_tc_002_expired_code`" in report          # the table is always there


def test_a_narrative_that_names_every_failure_is_published_and_labelled():
    good = lambda prompt, system=None: "- 1 failing: test_tc_002_expired_code"   # noqa: E731
    assert narrative_problems(good(""), SUMMARY) == []
    assert "### AI-generated narrative" in build_report(SUMMARY, llm=good)
```

</details>

**What it does**

- Unit tests for the pipeline code: what runs for a change, how reports are merged, and when a narrative is (not) published.
- No git, no model and no shop: small CSV texts, sample reports and fake narratives.

**Key lines**

- `changed_stories(OLD, NEW) == ["SHOP-1", "SHOP-3"]`: one edited story and one new story.
- `summarize(FIXTURES / "sample_reports")`: merging known reports gives known numbers.
- `vague = lambda prompt, system=None: "- Mostly fine, a few small issues."`: a narrative that skips a failure must not be published.

```text
$ python -m pytest tests/unit
..............................                                           [100%]
30 passed in 0.19s
```

Thirty tests: Monday to Wednesday's 24 and today's 6.

### Run the whole pipeline on your laptop

```text
$ python run_pipeline.py --fake
=== agent-unit-tests: -m pytest tests/unit -q --junitxml=reports/unit.xml
..............................                                           [100%]
30 passed in 0.17s
=== agent-unit-tests: exit code 0 (1s)
=== generate-tests: -m pipeline.generate --fake
What to run: not a merge request pipeline: run everything
ready         SHOP-12  tests/generated/test_shop_12.py
blocked       SHOP-9   3 questions for the product owner
needs_review  SHOP-15  generated/quantity.data.json
rejected      SHOP-21  Handoff contract broken: ['[] should be non-empty']
ready         SHOP-7   tests/generated/test_shop_7.py
ready         SHOP-30  generated/SHOP-30.api_plan.json
Wrote reports/agent_run.json. Exit code 0
=== generate-tests: exit code 0 (1s)
QA Shop (the test environment) at http://127.0.0.1:36359, with the planted bugs
=== ui-tests: -m pytest tests/ui tests/generated -q --base-url http://127.0.0.1:36359 --junitxml=reports/ui.xml --tb=no
...F......F.....                                                         [100%]
=========================== short test summary info ============================
FAILED tests/ui/test_quantity.py::test_quantity_field[D-04] - AssertionError:...
FAILED tests/generated/test_shop_12.py::test_tc_003_positive - AssertionError...
2 failed, 14 passed in 14.48s
=== ui-tests: exit code 1 (15s)
=== api-tests: -m pytest tests/api -q --junitxml=reports/api.xml --tb=no
...F..F..F                                                               [100%]
=========================== short test summary info ============================
FAILED tests/api/test_api_plans.py::test_planned_request[API-004] - Assertion...
FAILED tests/api/test_api_plans.py::test_planned_request[API-007] - Assertion...
FAILED tests/api/test_api_plans.py::test_planned_request[API-010] - Assertion...
3 failed, 7 passed in 0.22s
=== api-tests: exit code 1 (1s)
=== qa-report: -m pipeline.consolidate
Wrote reports/summary.json: 56 tests in 3 reports, 5 failing; stories: ready 3, blocked 1, needs_review 1, rejected 1
=== qa-report: exit code 0 (0s)
=== qa-report: -m pipeline.report --fake
## QA summary
| Test report | Passed | Failed | Skipped |
|---|---|---|---|
| api | 7 | 3 | 0 |
| ui | 14 | 2 | 0 |
| unit | 30 | 0 | 0 |
**Failing tests:** `api: test_planned_request[API-004]`, `api: test_planned_request[API-007]`, `api: test_planned_request[API-010]`, `ui: test_quantity_field[D-04]`, `ui: test_tc_003_positive`
**Blocked:** SHOP-9
**Needs review:** SHOP-15
**Ready:** SHOP-12, SHOP-7, SHOP-30
**Rejected:** SHOP-21
### AI-generated narrative
_Written by a model from the table above. The numbers and the pipeline result come from code._
- Overall: 5 failing and 51 passing tests: needs attention before merging.
- Failing: test_planned_request[API-004] (api tests).
- Failing: test_planned_request[API-007] (api tests).
- Failing: test_planned_request[API-010] (api tests).
- Failing: test_quantity_field[D-04] (ui tests).
- Failing: test_tc_003_positive (ui tests).
- Stories blocked: SHOP-9.
- Stories rejected: SHOP-21.
=== qa-report: exit code 0 (0s)
Pipeline result (from exit codes, never from the model):
  agent-unit-tests  passed
  generate-tests    passed
  ui-tests          FAILED
  api-tests         FAILED
  => FAILED. Read reports/summary.md
```

Read it stage by stage: the unit tests pass, the agents generate (one story blocked, one rejected), then **five failing tests: all four planted bugs** (and bug 2 twice, through the page and through the API). The report job runs anyway, and the pipeline result comes from exit codes, not from the narrative. Open `reports/summary.md` to see what the merge request would show.

Now the same tests against the shop with every bug fixed. `--skip-generate` reuses the files just generated:

```text
$ python run_pipeline.py --fake --no-bugs --skip-generate
=== agent-unit-tests: -m pytest tests/unit -q --junitxml=reports/unit.xml
..............................                                           [100%]
30 passed in 0.25s
=== agent-unit-tests: exit code 0 (1s)
QA Shop (the test environment) at http://127.0.0.1:53115, bugs fixed
=== ui-tests: -m pytest tests/ui tests/generated -q --base-url http://127.0.0.1:53115 --junitxml=reports/ui.xml --tb=no
................                                                         [100%]
16 passed in 4.59s
=== ui-tests: exit code 0 (5s)
=== api-tests: -m pytest tests/api -q --junitxml=reports/api.xml --tb=no
..........                                                               [100%]
10 passed in 0.21s
=== api-tests: exit code 0 (1s)
=== qa-report: -m pipeline.consolidate
Wrote reports/summary.json: 56 tests in 3 reports, 0 failing
=== qa-report: exit code 0 (0s)
=== qa-report: -m pipeline.report --fake
## QA summary
| Test report | Passed | Failed | Skipped |
|---|---|---|---|
| api | 10 | 0 | 0 |
| ui | 16 | 0 | 0 |
| unit | 30 | 0 | 0 |
**Failing tests:** none
### AI-generated narrative
_Written by a model from the table above. The numbers and the pipeline result come from code._
- Overall: 0 failing and 56 passing tests: all green.
=== qa-report: exit code 0 (0s)
Pipeline result (from exit codes, never from the model):
  agent-unit-tests  passed
  ui-tests          passed
  api-tests         passed
  => passed. Read reports/summary.md
```

Green: so the five failures were the shop's, not the tests'. Finally, the real thing: `python run_pipeline.py` runs every agent with Claude Code (about 12 calls, a few minutes).

---

## 7. Run it on GitLab

### The model in CI

A GitLab runner has no Claude Code login. `call_llm` in `shared/llm.py` therefore has a second provider, chosen by an environment variable: nothing in the agents changes.

```python
    provider = os.getenv("LLM_PROVIDER", "claude").lower()
    if provider == "gemini":
        return _gemini(prompt, system, temperature)
    if provider == "claude":
        return _claude_code(prompt, system)
    raise LLMError(f"Unknown LLM_PROVIDER {provider!r}: use claude or gemini")
```

`_gemini` sends the prompt to Google's Gemini API with your `GEMINI_API_KEY`. Free keys have low per-minute limits, so after a `429 Too Many Requests` it waits as long as Google asks (at most a minute) and tries again. Remember from 00-setup: on the free tier, Google may use what you send to improve its products. Send only course data, never anything confidential.

Want to try it before you push? In PowerShell: `$env:LLM_PROVIDER = "gemini"; python run_pipeline.py` (macOS / Linux: `LLM_PROVIDER=gemini python run_pipeline.py`). Close the terminal afterwards to go back to Claude Code.

### The pipeline file

Every job runs inside `day-4` (`cd day-4`), because your repository holds the whole `week-09` folder: `shared/` and the day folders. Artifact paths are relative to the repository, so they start with `day-4/`.

**Step 8 · Write `.gitlab-ci.yml`**: open the file and replace its TODO line with the code below.  
*Uses:* every `pipeline/` module, `requirements.txt`, `../shared/shop_app/server.py` · *Used by:* GitLab

<details>
<summary><b>Step 8</b> · <code>.gitlab-ci.yml</code> · complete file to paste</summary>

```yaml
# Week 9 Thursday: the QA pipeline on GitLab. The same four stages as run_pipeline.py.
#
# One-time setup in your GitLab project (lesson section 7):
#   Settings > CI/CD > General pipelines > CI/CD configuration file:  day-4/.gitlab-ci.yml
#   Settings > CI/CD > Variables:  GEMINI_API_KEY  (Masked, not Protected)

workflow:                                # when a pipeline is created at all
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
    - if: $CI_PIPELINE_SOURCE == "web"   # the "Run pipeline" button

stages: [validate, generate, test, report]

variables:
  LLM_PROVIDER: gemini                   # no Claude Code login on a runner: call_llm uses Gemini
  SHOP_BUGS: "on"                        # set to "off" when you run the pipeline to see it green
  PIP_CACHE_DIR: $CI_PROJECT_DIR/.cache/pip

default:
  image: python:3.12
  cache:
    paths: [.cache/pip]
  before_script:
    - cd day-4                           # the repository holds shared/ and the day folders
    - pip install -q -r requirements.txt

agent-unit-tests:
  stage: validate
  script:
    - python -m pytest tests/unit --junitxml=reports/unit.xml
  artifacts:
    when: always
    paths: [day-4/reports/]
    reports:
      junit: day-4/reports/unit.xml

generate-tests:
  stage: generate
  variables:
    GIT_DEPTH: 0                         # full history, so git diff can find the merge request base
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      changes: [day-4/data/**/*, day-4/agents/**/*]
    - if: $CI_PIPELINE_SOURCE == "web"
  script:
    - python -m pipeline.generate
  timeout: 20m
  retry:
    max: 2
    when: [runner_system_failure, api_failure]   # infrastructure only, never test failures
  allow_failure:
    exit_codes: 3                        # an agent stayed invalid: flagged in the report, not a blocker
  artifacts:
    when: always
    paths: [day-4/generated/, day-4/tests/generated/, day-4/reports/]

ui-tests:
  stage: test
  needs:
    - agent-unit-tests                   # never test with broken agent code
    - job: generate-tests
      optional: true                     # use this pipeline's generated files if generation ran
  script:
    - python -m playwright install --with-deps chromium
    - python ../shared/shop_app/server.py --port 8000 > shop.log 2>&1 &
    - python -m pipeline.shop --wait http://localhost:8000
    - python -m pytest tests/ui tests/generated --base-url http://localhost:8000
        --tracing retain-on-failure --junitxml=reports/ui.xml
  artifacts:
    when: always
    paths: [day-4/reports/, day-4/test-results/]
    reports:
      junit: day-4/reports/ui.xml

api-tests:
  stage: test
  needs:
    - agent-unit-tests
    - job: generate-tests
      optional: true
  variables:
    API_BASE_URL: http://localhost:8000/api
  script:
    - python ../shared/shop_app/server.py --port 8000 > shop.log 2>&1 &
    - python -m pipeline.shop --wait http://localhost:8000
    - python -m pytest tests/api --junitxml=reports/api.xml
  artifacts:
    when: always
    paths: [day-4/reports/]
    reports:
      junit: day-4/reports/api.xml

qa-report:
  stage: report
  when: always                           # even when tests failed: that is when the report matters most
  script:
    - python -m pipeline.consolidate
    - python -m pipeline.report
  artifacts:
    when: always
    expose_as: "QA summary"
    paths: [day-4/reports/summary.md, day-4/reports/summary.json]
```

</details>

**What it does**

- The GitLab pipeline: the same four stages as `run_pipeline.py` (validate, generate, test, report), run on GitLab's machines.
- In CI the model is Gemini, with your key stored as a masked variable. Each test job starts its own QA Shop.

**Key lines**

- `LLM_PROVIDER: gemini`: `call_llm` uses Gemini instead of Claude Code.
- `changes: [day-4/data/**/*, day-4/agents/**/*]`: in a merge request, generation runs only when stories or agents change.
- `exit_codes: 3` (under `allow_failure`) and `when: always`: an invalid agent is a warning, and the report always runs.

What to notice, by section:

- **§1** `workflow:rules` decides when a pipeline is created: merge requests, the default branch, and the **Run pipeline** button. Unit tests come first, and the test jobs `need` them.
- **§2** `rules: changes` on `generate-tests`: in a merge request it runs only if `data/` or `agents/` changed. `GIT_DEPTH: 0` fetches the history `git diff` needs.
- **§3** `ui-tests` installs Chromium, starts the shop, and keeps traces of failures.
- **§4** `retry` for infrastructure only; `allow_failure: exit_codes: 3`; a `timeout`.
- **§5–6** `qa-report` runs `when: always`, and `expose_as` puts a **QA summary** link on the merge request.
- `SHOP_BUGS` is read by the shop: `"on"` keeps the planted bugs, `"off"` fixes them.

### Push and run

1. **Create a project.** In GitLab: **New project → Create blank project**, name `qa-week-09`, visibility *Private*, and **untick** "Initialize repository with a README".
2. **Push your week-09 folder.** In PowerShell, from `$HOME\qa-course\week-09` (copy the URL from the new project's page):

    ```powershell
    git init -b main
    git add .
    git commit -m "Week 9 agent pipeline"
    git remote add origin https://gitlab.com/<your-username>/qa-week-09.git
    git push -u origin main
    ```

3. **Point GitLab at the pipeline file.** **Settings → CI/CD → General pipelines → CI/CD configuration file**: `day-4/.gitlab-ci.yml`. Save.
4. **Add your key.** **Settings → CI/CD → Variables → Add variable**: key `GEMINI_API_KEY`, value your key, visibility **Masked**, and **untick** *Protect variable* (so merge request branches can use it).
5. **Run it.** **Build → Pipelines → Run pipeline** on `main`. With no merge request there is no diff, so `generate-tests` runs every agent with Gemini. Expect a red pipeline: `ui-tests` and `api-tests` fail on the planted bugs, and `qa-report` still runs. Open the `qa-report` job's artifacts (or **Browse**) and read `summary.md`.
6. **Prove the tests are right.** **Run pipeline** again and add the variable `SHOP_BUGS` = `off` in the form. Green: the same tests against a shop with no bugs.
7. **Try a merge request.** Create a branch, edit one story's acceptance criteria in `day-4/data/jira_export.csv`, commit, push, and open a merge request. `generate-tests` regenerates only that story (read its log: `What to run: changed stories: ...`). Then change a line in an agent's `instructions.md` in the same branch: every story is regenerated.

Read the `generate-tests` log after each run: a live model's output differs from the fake's. If Gemini's generated tests fail with `SHOP_BUGS=off`, the generated tests are wrong, not the shop. That is the triage question from section 4.

---

## Today's files: what uses what

| File | You write or provided | Uses | Used by |
|---|---|---|---|
| `pipeline/changes.py` | step 3 | `git`, `data/jira_export.csv` | `pipeline/generate.py` |
| `pipeline/generate.py` | step 4 | step 3, Monday's chain, every agent | `run_pipeline.py`, `generate-tests` |
| `pipeline/consolidate.py` | step 5 | `reports/*.xml`, `reports/agent_run.json` | `run_pipeline.py`, `qa-report` |
| `pipeline/report.py` | step 6 | `shared/llm.py`, `reports/summary.json` | `run_pipeline.py`, `qa-report` |
| `tests/unit/test_pipeline.py` | step 7 | steps 3, 5, 6 | `pytest`, `agent-unit-tests` |
| `.gitlab-ci.yml` | step 8 | every `pipeline/` module | GitLab |
| `run_pipeline.py`, `pipeline/shop.py` | provided | everything above, `shared/shop_app` | you |
| `shared/llm.py` | provided | Claude Code, or Gemini with `LLM_PROVIDER=gemini` | every agent |

| Command | Calls the model? |
|---|---|
| `python -m pipeline.changes --demo` | No |
| `python -m pipeline.generate --fake`, `python run_pipeline.py --fake` | No (`shared/fake_llm.py`) |
| `python run_pipeline.py` | Yes: about 12 Claude Code calls (11 agent calls and the report narrative) |
| A GitLab pipeline with `generate-tests` | Yes: about 12 Gemini calls |
| `python -m pytest tests/unit` | No |

---

## Use cases

- **Story-driven MRs:** a product owner updates a story, and the pipeline regenerates and runs that story's tests automatically.
- **Prompt regression:** someone edits an agent's instructions, and the pipeline re-runs every story and shows any new contract failures.
- **Release readiness:** the consolidated summary becomes the single QA status for the release discussion.

---

## Key takeaways

- Agents run as **ordinary pipeline jobs**: unit tests first, generation next, execution after, reporting last.
- Use **`rules: changes`** and changed-file detection so model calls happen only when needed.
- Run generated tests against a **test environment URL**, with traces kept on failure.
- **Classify failures**: retries for infrastructure, distinct exit codes for agent failures, no blind retries of tests.
- **Code computes results. The model only narrates them**, and the narrative is checked before it is published.
- The **provider** is configuration: Claude Code on your laptop, Gemini in CI, the same agents.

### Check your understanding

1. Why should a change to an agent's instructions trigger a run on every story?
2. Why is `retry: when: script_failure` a bad idea for test jobs?
3. The pipeline is red. How do you decide whether the shop or a generated test is wrong?
4. What may the model write in the QA report, and what must come from code?

---

## Sources & further reading (optional)

- GitLab — *CI/CD YAML syntax reference* (`rules:changes`, `needs`, `retry`, `allow_failure`, `artifacts`): https://docs.gitlab.com/ci/yaml/
- GitLab — *Unit test reports* (JUnit in merge requests): https://docs.gitlab.com/ci/testing/unit_test_reports/
- GitLab — *CI/CD variables* (masked variables, predefined variables): https://docs.gitlab.com/ci/variables/
- Playwright (Python) — *Continuous Integration*: https://playwright.dev/python/docs/ci
- Playwright (Python) — *Trace viewer*: https://playwright.dev/python/docs/trace-viewer
- Gemini API — *Rate limits*: https://ai.google.dev/gemini-api/docs/rate-limits
- pytest — *Managing pytest's output* (JUnit XML): https://docs.pytest.org/en/stable/how-to/output.html
