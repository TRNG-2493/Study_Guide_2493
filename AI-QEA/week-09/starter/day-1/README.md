# Week 9 · Monday: Agent Chaining

Your folder for [Monday's lesson](../../day-1-agent-chaining.md). Run every command from inside this folder (`day-1`), with your virtual environment active.

```text
python check_progress.py      which steps are done, and the next one
python day1.py <command>      the "Run it" checkpoints in the lesson
python -m pytest tests        your tests (Step 11)
```

**Today in one sentence:** you build the *chain*: the code around two finished agents that reads Jira stories, sends each one to the right agent in the right order, checks what passes between them, retries when the model fails, and keeps going when one story goes wrong.

| You write (TODO now) | Step | Section |
|---|---|---|
| [`chain/ingest.py`](#chain-the-code-you-write-today) | 3 | 1. Ingestion |
| [`chain/sequential.py`](#chain-the-code-you-write-today) | 4 | 2. Sequential chains |
| [`chain/router.py`](#chain-the-code-you-write-today) | 5 | 3. Conditional chains |
| [`chain/handoff.py`](#chain-the-code-you-write-today) | 6 | 4. Handoffs |
| [`chain/batch.py`](#chain-the-code-you-write-today) | 7 | 5. Error handling |
| [`chain/retry.py`](#chain-the-code-you-write-today) | 8 | 6. Retries |
| [`chain/agents.py`](#chain-the-code-you-write-today) | 9 | 6. Retries |
| [`chain/invariants.py`](#chain-the-code-you-write-today) | 10 | 7. Pipeline validation |
| [`tests/test_chain.py`](#tests) | 11 | 7. Pipeline validation |

---

## How it fits together

**`python day1.py run --fake`**: the whole chain, every story (the command you build towards):

```text
day1.py  cmd_run()
  ├─ chain/ingest.py      load_stories("data/jira_export.csv")      CSV rows → [{source_id, story, criteria}, ...]
  ├─ chain/agents.py      make_agents(fake_llm)                     → analyze(), design()
  ├─ chain/batch.py       process_batch(stories, analyze, design)   one story at a time; errors recorded, never fatal
  │    └─ chain/router.py  process_story(story, analyze, design)
  │         ├─ analyze(story)                                       ── see "one agent call" below
  │         ├─ status "needs_clarification"? → result "blocked" (questions for a human), stop here
  │         ├─ design(story)                                        ── see "one agent call" below
  │         └─ open questions?  → "needs_review", otherwise → "ready"
  ├─ chain/invariants.py  validate_package(source, result)          every criterion covered? source_id kept?
  └─ writes runs/<date-time>-fake/results.json
```

**One agent call**, inside `analyze()` or `design()` (from `chain/agents.py`):

```text
analyze(story)
  ├─ chain/handoff.py   handoff(story, analysis_agent.SPEC["input_schema"])   wrong shape? ValueError: no model call
  └─ chain/retry.py     call_with_retry(analysis_agent.run, story)
       └─ agents/requirements_analysis/agent.py   run(story, llm, feedback)
            └─ shared/agent_base.py               run_agent(...)               see ../shared/README.md
       ├─ LLMError?          wait (1 s, 2 s, ...) and try again
       └─ AgentOutputError?  try again, sending the problems back to the model as feedback
```

**What each result status means:**

| Status | Set by | Meaning |
|---|---|---|
| `ready` | `process_story()` | Test cases designed, no doubts |
| `needs_review` | `process_story()` | Test cases designed, but the designer asked questions: a person checks them |
| `blocked` | `process_story()` | The story is too vague to test: questions go back to the product owner |
| `rejected` | `process_batch()` | The input broke a contract (`ValueError`): retrying can't help |
| `failed` | `process_batch()` | The model's reply stayed invalid after every retry (`AgentOutputError`) |

The other commands (`stories`, `sequence`, `route`, `handoff`, `batch`, `retry`, `agents`) each run **one piece** of this, so you can see each step work before the next one exists. `agents` (Step 9) runs "one agent call" below on its own: SHOP-12 through both wrapped agents, then SHOP-21 stopped by the handoff check with no model call.

---

## File guide

### chain/: the code you write today

| File | What it does | Key functions | Called by |
|---|---|---|---|
| `ingest.py` | Reads the Jira CSV export and turns each row into the agents' input shape. Splits the acceptance criteria into a list, one per line, without the `- ` bullets. | `load_stories(csv_path)` → `[{"source_id", "story", "criteria"}]` | `day1.py` (every command); Tuesday on: the full chain |
| `sequential.py` | The simplest chain: each step gets the previous step's output. | `run_chain(data, steps)` | `day1.py sequence` |
| `router.py` | A **conditional** chain: code, not the model, decides what happens next, based on the analysis agent's `status`. | `process_story(story, analyze, design)` → one result dict | `process_batch()`; `day1.py route` |
| `handoff.py` | Checks data against the **next** agent's input schema before handing it over, so a broken handoff fails at once, with a clear message, before any model call. | `handoff(data, next_input_schema)`; `envelope(source_id, step, payload)` wraps output with traceability metadata | `chain/agents.py`; `day1.py handoff` |
| `batch.py` | Runs many stories. Turns each story's error into a recorded result (`rejected` or `failed`), so one bad story can't stop the others. | `process_batch(stories, analyze, design)` → list of results | `day1.py batch`, `day1.py run` |
| `retry.py` | Retries with the right strategy for each error: backoff with jitter for `LLMError` (the call failed), retry **with feedback** for `AgentOutputError` (the reply was wrong). Gives up after `max_attempts`. | `call_with_retry(agent, data, max_attempts=3, base_delay=1.0)` | `chain/agents.py`; `day1.py retry` |
| `agents.py` | Wires the real agents together: each one gets a handoff check and retries. Choosing the model happens here, once. | `make_agents(llm=None)` → `(analyze, design)` | `day1.py agents`, `day1.py run`; Tuesday on: the full chain |
| `invariants.py` | Rules for the **whole chain**, not one agent: the `source_id` survived, and every criterion has at least one test. | `validate_package(source, package)` → list of problems | `day1.py run` |
| `__init__.py` | Empty: makes `chain` a package. | — | — |

### agents/: the two agents (provided, finished)

Each agent is a folder of four text files plus a small `agent.py`. The pipeline itself is in [`shared/agent_base.py`](../shared/README.md#agent_basepy-the-agent-pipeline).

| File | What it is |
|---|---|
| `instructions.md` | The system prompt: role, task, rules, output format. Its first line (`ROLE: …`) is also how the fake model recognizes the agent. |
| `prompt_template.txt` | The task prompt, with `$story`, `$criteria`, `$input_json` and `$schema` placeholders that `render()` and `run_agent()` fill in. |
| `input.schema.json`, `output.schema.json` | The agent's contracts: what it accepts, and what its reply must look like. |
| `agent.py` | `SPEC = load_spec(...)`, plus `render(story)` (fills the template), `rules(story, output)` (the checks a schema can't do), and `run(story, llm=None, feedback=None)`. |

| Agent | What it does | Its extra rules (`rules()`) |
|---|---|---|
| `requirements_analysis/` | Agent 1: **reports** problems in a story (ambiguous, untestable, missing condition, contradiction). It doesn't fix them. Answers `testable` or `needs_clarification`. | Quoted text must really appear in the story (`quotes_are_real()`); criterion numbers must exist; the status must match the issues. You look inside it on Tuesday. |
| `test_case_designer/` | Agent 2: your Week 8 agent. Writes test cases per criterion, now with `source_id` and a `layer` (`ui` or `api`). | Week 8's `business_rules()` (unique IDs, a positive and a negative case per criterion), the same `source_id`, and every `ui` case names a visible element in quotes. |

### data/

| File | What it is |
|---|---|
| `jira_export.csv` | Five shop stories exported from Jira (`Issue key`, `Summary`, `Acceptance Criteria`): the chain's input. SHOP-9 is vague on purpose (it gets `blocked`), SHOP-15 makes the designer ask a question (`needs_review`), and SHOP-21 has no acceptance criteria, which breaks the input contract (`rejected`). |

### tests/

| File | What it tests |
|---|---|
| `test_chain.py` (Step 11) | Each chain piece with **fake agents** written in the test: no model, no fake LLM. CSV normalizing, the sequential chain, routing (blocked, needs review), handoff rejection, the batch recording each error type, retry with feedback, retry with backoff (with `time.sleep` patched out), and the invariants. |

### Provided helpers

| File | What it does |
|---|---|
| `day1.py` | One command per checkpoint: `stories`, `sequence`, `route`, `handoff`, `batch`, `retry`, `agents`, `run`. `--fake` passes `fake_llm` as the model; without it, each agent call is a live Claude Code call (`sequence` and `agents`: 2, `route`: 5, `batch` and `run`: 7). If you run a command before writing its file, `need()` tells you which step is missing. |
| `check_progress.py` | Lists the files you write today, ticks the finished ones (no `TODO` left, valid Python), and names the next step. Never changes your files. |
| `starter_path.py` | Finds the `shared/` folder by looking upwards, and adds it to Python's search path. `day1.py` and `conftest.py` import it first. |
| `conftest.py` | Makes `pytest` find `shared/` too (imports `starter_path`). |
| `agents/__init__.py`, `chain/__init__.py` | Empty: make the folders Python packages. |

Outputs: `runs/<date-time>-fake/results.json` (or `-live`), written by `day1.py run`.

The finished folder is [`../solutions/day-1/`](../solutions/day-1/).
