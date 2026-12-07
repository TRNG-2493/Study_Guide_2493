# shared/: the code every Week 9 day uses

Provided and finished: **you never edit these files.** Every day folder (`day-1` … `day-4`) finds this folder by looking upwards (`starter_path.py`), so keep the day folders inside your copied `week-09` folder.

| File | Purpose in one line |
|---|---|
| [`llm.py`](#llmpy-the-model-call) | Sends a prompt to the model and returns its text: Claude Code on your laptop, Gemini in GitLab |
| [`agent_base.py`](#agent_basepy-the-agent-pipeline) | The Week 8 agent pipeline: check input → build prompt → call model → check reply |
| [`fake_llm.py`](#fake_llmpy-the-scripted-model) | A pretend model for `--fake` runs: offline, instant, same answer every time |
| [`shop_app/`](shop_app/README.md) | The QA Shop: the website and orders API your generated tests run against (Tuesday on) |
| `__init__.py` | Empty: makes `shared` a Python package, so you can write `from shared.llm import call_llm` |

---

## How the pieces fit together

Every agent call in the week goes through the same three layers. One run of Monday's analysis agent:

```text
day1.py run
  └─ chain code (your files: router, batch, retry...)
       └─ agents/requirements_analysis/agent.py   run(story, llm=...)
            └─ shared/agent_base.py               run_agent(SPEC, story, render, rules, llm)
                 ├─ schema_errors(input_schema, story)      the input fits the contract?
                 ├─ template.substitute(...)                 build the prompt
                 ├─ llm(prompt, system=instructions)         ──► fake_llm()   with --fake
                 │                                           ──► call_llm()   live: Claude Code or Gemini
                 ├─ parse_json_reply(reply)                  text → Python dict
                 ├─ schema_errors(output_schema, output)     the reply fits the contract?
                 └─ rules(story, output)                     the agent's own checks
            ◄── a validated dict, or AgentOutputError / LLMError / ValueError
```

Which model answers is decided **once**, by the `llm` argument: `fake_llm` with `--fake`, `None` without it. `None` means "use the real one", so `run_agent()` falls back to `call_llm()`.

---

## llm.py: the model call

**What it does:** one function, `call_llm()`, that every agent uses to talk to a model. The rest of the code never knows which model answered. That is what lets the same agents run on your laptop (Claude Code) and in GitLab (Gemini) without any change.

| Function | What it does | Called by, and when |
|---|---|---|
| `call_llm(prompt, *, system=None, temperature=0.0)` | Reads `LLM_PROVIDER` (`claude` by default, or `gemini`) and sends the prompt there. Returns the reply as **plain text**: the caller must parse and check it. | `run_agent()` in `agent_base.py`, once per agent attempt, whenever you run without `--fake`. Thursday's `pipeline/report.py` also calls it for the AI-written summary. |
| `_claude_code(prompt, system)` | Runs `claude -p` (Claude Code, non-interactive) as a separate program: no tools, one turn, in an empty temporary folder so no `CLAUDE.md` or settings leak in. The system prompt goes in a temporary file. | `call_llm()`, when `LLM_PROVIDER` is `claude` (your laptop). |
| `_gemini(prompt, system, temperature)` | Sends the prompt to Google's Gemini REST API with `GEMINI_API_KEY`. After a `429 Too Many Requests` it waits as long as Google asks (at most 60 s) and tries again, up to 3 times. | `call_llm()`, when `LLM_PROVIDER` is `gemini` (Thursday's GitLab pipeline). |
| `_gemini_error(err)` | Reads Google's error message and its suggested wait time. | `_gemini()`, on an HTTP error. |
| `embed(text)` | Not available with Claude Code: raises `NotImplementedError`. Kept for Week 10. | Nothing in Week 9. |

| Exception | Meaning | Who handles it |
|---|---|---|
| `LLMError` | The **call itself** failed: Claude Code not installed or not signed in, timeout, rate limit, no API key. Nothing was wrong with your prompt. | Monday's `chain/retry.py` (`call_with_retry()`) waits and retries it. The `dayN.py` runners print "MODEL ERROR" and a hint. |

**Settings** (environment variables, all optional): `LLM_PROVIDER` (`claude` or `gemini`), `CLAUDE_MODEL`, `CLAUDE_TIMEOUT` (default 180 s), `CLAUDE_BIN`, `CLAUDE_BARE`, `LLM_VERBOSE=1` (prints one line per call: handy in a live demo), `GEMINI_API_KEY`, `GEMINI_MODEL` (default `gemini-2.5-flash`), `GEMINI_TIMEOUT`.

---

## agent_base.py: the agent pipeline

**What it does:** the five-step pipeline from Week 8, written once and shared by every agent. An agent folder holds four files (`instructions.md`, `prompt_template.txt`, `input.schema.json`, `output.schema.json`). Its `agent.py` adds only two small functions: `render()` fills the template and `rules()` checks what a schema can't.

| Name | What it does | Called by, and when |
|---|---|---|
| `load_spec(folder)` | Reads the agent folder's four files into one dict: `instructions`, `template`, `input_schema`, `output_schema`. | Each `agents/*/agent.py`, once, when it is imported: `SPEC = load_spec(...)`. |
| `run_agent(spec, data, render, rules, llm=None, feedback=None)` | **The pipeline.** ① checks `data` against the input schema (`ValueError` if wrong) ② fills the template ③ adds the `feedback` from a failed attempt, if any ④ calls the model ⑤ parses the reply and checks it against the output schema, then the agent's `rules()`. Returns the checked dict, or raises `AgentOutputError`. | Every agent's `run()` function, once per attempt. |
| `parse_json_reply(reply)` | Turns the model's text into a dict. Strips markdown fences (```` ```json ````), and raises `ValueError` on anything that isn't JSON. | `run_agent()`, step ⑤. |
| `schema_errors(schema, data)` | Every JSON Schema problem, as readable `path: message` strings. An empty list means valid. | `run_agent()`, on the input (step ①) and on the reply (step ⑤). |
| `numbered(items)` | `["a", "b"]` → `"1. a\n2. b"`: criteria are numbered in prompts. | Agents' `render()` functions. |
| `LLM` | A module-level default model. `None` = the real one. | Only the older reference chain (`examples/week-09/qa-chain`) sets it. The day folders pass `llm=` to each agent instead. |

| Exception | Meaning | Who handles it |
|---|---|---|
| `AgentOutputError` | The model **did reply**, but the reply broke the contract (not JSON, wrong schema, or a rule failed). Carries `.problems` (the list of reasons) and `.raw_reply`. | `call_with_retry()` retries it **with feedback**: the problems go back to the model. `process_batch()` records it as `failed`. |
| `ValueError` | The **input** was wrong, before any model call. Retrying can't fix it. | `process_batch()` records it as `rejected`. |

---

## fake_llm.py: the scripted model

**What it does:** stands in for the model in `--fake` runs and in tests. It reads the first line of the agent's instructions (`ROLE: You are …`) to tell which agent is calling, reads the input JSON out of the prompt, and builds a reply that follows that agent's rules. It is a **test double**: it proves the plumbing (handoffs, routing, files, reports, exit codes), not whether a real model writes good tests.

| Name | What it does | Used when |
|---|---|---|
| `fake_llm(prompt, system=None, temperature=0.0)` | Same signature as `call_llm()`, so it can be passed anywhere as `llm=fake_llm`. Picks a reply builder from `AGENTS` by the ROLE line. | Every `--fake` run, and the unit tests. |
| `AGENTS` | Maps the start of each agent's ROLE line to its reply builder. | `fake_llm()`. |
| `_analysis(story)` | Monday's requirements analysis: flags the vague words in `VAGUE_WORDS` ("fast", "easily"...) as ambiguous. | Monday on. |
| `_test_cases(story)` | Monday's test case designer: a positive and a negative case per criterion. | Monday on. |
| `_enhancement(data)`, `_test_data(data)`, `_script(data)`, `_test_body(...)` | Tuesday's three agents: rewritten stories, test data, Playwright scripts. | Tuesday on. |
| `_api_plan(data)` | Wednesday's API request agent. | Wednesday on. |
| `_qa_summary(summary)` | Thursday's AI-written QA summary (plain text, not JSON). | Thursday. |
| `_input(prompt)` | Cuts the input JSON out of a rendered prompt. | Every builder. |

**Why the fake's answers are always the same:** no randomness, no network. That's what makes `--fake` runs good for checking your code, and useless for judging a real model.

---

## Where to look next

- [`shop_app/README.md`](shop_app/README.md): the QA Shop's pages, data, API, planted bugs, and how its code works.
- Each day's `README.md`: what you write that day, and how its files fit together.
