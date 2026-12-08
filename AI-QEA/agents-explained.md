# How the agents work: `agent.py`, the real LLM and the fake LLM

Week 9 notes. They cover the agents in `agents/` (finished copies are in `solutions/day-3/agents/`), the shared engine in `shared/agent_base.py`, the real model in `shared/llm.py` and the fake model in `shared/fake_llm.py`.

---

## 1. What is in an agent folder

```text
agents/<name>/
  instructions.md        system prompt: ROLE, TASK, RULES, OUTPUT (Day 3, Step 3 has you write this one)
  prompt_template.txt    user prompt with $placeholders
  input.schema.json      what valid input looks like
  output.schema.json     what a valid reply looks like
  agent.py               the code, made of the 4 parts below
```

The agents:

| Folder | What it does |
|---|---|
| `requirements_analysis` | Reports problems in a story (it does not fix them) |
| `requirements_enhancement` | Rewrites the acceptance criteria; a person approves the result |
| `test_case_designer` | Writes test cases, each with a `ui` or `api` layer |
| `test_data` | Writes test values for a field, labelled accept or reject |
| `playwright_script` | Writes a Playwright test file |
| `api_request` | Writes a plan of HTTP requests for the orders API |

---

## 2. The 4 parts of every `agent.py`

### 1. `SPEC = load_spec(pathlib.Path(__file__).parent)`
Loads the four text and JSON files from the agent's own folder into one dict: instructions, template, input schema and output schema. This means the prompt and the contracts live in files, not in code.

### 2. `render(data) -> dict`
Turns the input data into the strings that fill the `$placeholders` in `prompt_template.txt`. For example, `api_request` uses `json.dumps` on the spec and test data. The agents that work from requirements number the acceptance criteria with `numbered()`, so the model can point to "criterion 2".

### 3. `rules(data, output) -> list[str]`
These are the **business rules**: checks that a JSON schema can't express. The function returns a list of problems, and an empty list means the output passed. This is where the agents differ most:

| Agent | What its `rules` checks |
|---|---|
| `requirements_analysis` | Quoted text really appears in the story; the status matches the issues it found |
| `requirements_enhancement` | Every refined criterion comes from an original one, and none was dropped |
| `test_case_designer` | IDs are unique; each criterion has a positive and a negative case; each UI step names an element in quotes |
| `test_data` | Plain code recomputes accept/reject for every value; the boundary values min−1, min, max, max+1 are all present |
| `playwright_script` | Static analysis with `ast`: the code parses, there is one test function per test case, no `sleep` and no hard-coded URLs |
| `api_request` | `check_plan`: real endpoints only, documented statuses only, no `Authorization` header. `coverage_problems`: every operation has a 2xx and a 4xx request |

These checker functions often have names of their own (`check_plan`, `check_playwright_script`) so that `day3.py` and the tests can call them directly.

### 4. `run(data, llm=None, feedback=None)`
This is a one-liner that hands everything to the shared engine:

```python
def run(data: dict, llm=None, feedback=None) -> dict:
    return run_agent(SPEC, data, render, rules, llm=llm, feedback=feedback)
```

- `llm` chooses which model answers. See sections 4 and 5.
- `feedback` carries the problems from the previous attempt, for a retry.

---

## 3. What `run_agent` does (`shared/agent_base.py`)

1. **Chooses the model:** `llm = llm or LLM or call_llm`. The model passed in wins. Next comes a module-wide override (`agent_base.LLM`). If neither is set, it uses the real model.
2. **Validates the input** against `input.schema.json` and raises `ValueError` if it doesn't match.
3. **Builds the prompt.** It fills the template with `render(data)` plus `$input_json` and `$schema`, then adds any retry feedback:
   *"Your previous reply was rejected for these reasons: … Return a corrected reply that fixes every problem."*
4. **Calls the model:** `reply = llm(prompt, system=spec["instructions"])`. `instructions.md` becomes the system prompt.
5. **Parses the reply** as JSON. Markdown fences are tolerated; anything else that isn't JSON is an error.
6. **Validates the output** against `output.schema.json`. Only if the structure is valid does it run `rules()`, because the rules assume the fields exist.
7. **Returns the output or raises `AgentOutputError`.** The error carries the list of problems and the raw reply, which the caller can send back as `feedback`.

**The pattern:** the LLM generates, and plain code checks. The schema guards the structure, `rules()` guards the meaning, and nothing an agent produces moves on to the next step until both pass.

```text
data ─► input schema ─► render + template ─► llm(prompt, system=instructions)
                                                     │
            output ◄── rules() ◄── output schema ◄── parse JSON
               │
     problems? ─► AgentOutputError ─► call_with_retry sends them back as feedback
```

---

## 4. The `llm` parameter: what a "model" is here

To an agent, a model is just **a function**:

```python
def some_llm(prompt: str, system: str | None = None, temperature: float = 0.0) -> str: ...
```

It takes text and returns text. Any function with this shape can be the model. That is why every agent takes `llm` as a parameter: you can swap the model without changing the agent.

### The real model: `call_llm` in `shared/llm.py`

When `llm` is `None`, `run_agent` uses `call_llm`, which sends the prompt to a real LLM. The provider comes from the `LLM_PROVIDER` environment variable:

| `LLM_PROVIDER` | What it calls | Needs |
|---|---|---|
| `claude` (default) | Claude Code in non-interactive mode: `claude -p --output-format json --tools "" --max-turns 1` | The `claude` command on PATH and signed in |
| `gemini` | Google's Gemini REST API | `GEMINI_API_KEY`. Used in the Day 4 GitLab pipeline, which has no Claude Code login |

Details about the Claude Code call:
- **It's a plain model call.** `--tools ""` means Claude cannot read or edit files, and `--max-turns 1` limits it to one reply.
- **It runs in an empty temp folder**, so it doesn't pick up the repo's `CLAUDE.md`, hooks or settings.
- **The system prompt goes in a file** (`--system-prompt-file`), which is safe for long, multi-line text on every OS.
- **Failures raise `LLMError`:** Claude Code not installed, not signed in, a timeout, or a rate limit. `call_with_retry` treats this as a *transport* error and retries with backoff.
- **Replies can vary between runs.** Claude Code has no temperature setting.

Optional settings (environment variables): `CLAUDE_MODEL` (for example `sonnet` or `opus`), `CLAUDE_TIMEOUT` (default 180 s), `CLAUDE_BIN`, `CLAUDE_BARE=1` (for CI), and `LLM_VERBOSE=1` (prints one line per call with time and sizes, which is handy in a live demo).

Keep API keys in environment variables, never in code.

---

## 5. The fake model: `--fake` and `shared/fake_llm.py`

Every lesson command that calls a model accepts `--fake`:

```powershell
python day3.py plan --fake      # scripted model: offline, instant, same output every time
python day3.py plan             # live: each agent call runs claude -p
```

In `day3.py` the switch is just:

```python
llm = None                                   # None -> run_agent uses the real call_llm
if args.fake:
    from shared.fake_llm import fake_llm as llm
plan = call_with_retry(partial(module.run, llm=llm), data)
```

### How `fake_llm` works

It has the same signature as `call_llm`, so the agent can't tell the two apart. Instead of calling a model, it:

1. **Works out which agent is calling** by reading the first line of the system prompt (the `ROLE:` line in `instructions.md`) and looking it up in a table:
   ```python
   AGENTS = {
       "You are a senior QA analyst who reviews": _analysis,
       "You are a senior QA analyst who rewrites": _enhancement,
       "You are a senior QA analyst who writes": _test_cases,
       "You are a QA engineer who designs test data": _test_data,
       "You are a test automation engineer": _script,
       "You are an API test designer": _api_plan,
   }
   ```
   **Note:** this is why your `instructions.md` must keep the expected ROLE line. Change it, and `--fake` can't find a builder for your agent.
2. **Reads the input JSON** back out of the prompt (the text between `Input (JSON):` and `Return JSON that matches`).
3. **Builds a correct reply with plain code** and returns it as a JSON string. For example, `_api_plan` writes:
   - a `GET /orders/{id}` request expecting 200 for each existing order, and one for the unknown order expecting 404;
   - a `POST /orders` request expecting 201 with a valid item, plus requests expecting 400 for an empty list, an unknown SKU, and quantities below and above the range.

That reply still goes through the full `run_agent` pipeline: JSON parsing, the output schema and `rules()`. So a fake run also checks your schemas and rules.

### Real vs fake: when to use which

| | Real (`call_llm`) | Fake (`fake_llm`) |
|---|---|---|
| Needs | Claude Code signed in (or a Gemini key) | Nothing: offline |
| Speed | Seconds per call | Instant |
| Output | Can vary between runs | Same every time |
| Proves | Your instructions get a *real* model to produce good output | The **plumbing** works: prompt rendering, schemas, rules, handoffs, files, reports |
| Use for | Live demos; judging prompt quality | First runs, unit tests, CI, checking your code before you spend model calls |

`fake_llm` is a **test double**, like the mocks in Week 4. A green fake run proves the pipeline is wired correctly. It does **not** prove a real model will follow your instructions; only a live run shows that.

### Fakes in unit tests

Because `llm` is a parameter, a test can pass in its own tiny fake with a canned reply:

```python
def test_plan_with_undocumented_status_is_rejected():
    bad = json.dumps({"requests": [ ... expected_status 418 ... ]})
    with pytest.raises(AgentOutputError):
        agent.run(data, llm=lambda prompt, system=None, **kw: bad)
```

No network, login or API key is needed, and each agent in a chain can get its own reply. You could also patch `call_llm` with `unittest.mock`.

---

## 6. Retries: where `feedback` comes from (`chain/retry.py`)

`call_with_retry(agent, data, max_attempts=3)` treats the two kinds of failure differently:

- **`LLMError` (transport):** the call itself failed. It waits with exponential backoff plus jitter, then tries again with the same prompt.
- **`AgentOutputError` (contract):** the model replied, but the reply broke the schema or the rules. It retries straight away, passing `feedback=err.problems`, so the next prompt says exactly what to fix.

After the last attempt, the error is raised to the caller. `day3.py` then prints *"MODEL ERROR … Check that Claude Code is installed and signed in, or use --fake."*
