# Week 8 test case designer agent

The agent designed in W8 D4 and built in W8 D5: the **finished solution** of the
starter in [`week-08/starter/day-5/qa-agent/`](../../../week-08/starter/day-5/qa-agent/).
Students start there; the lesson shows every file in full. `tests/test_scripts.py`
is an extra, instructor-side test and is not in the starter.

Run everything from this folder (`qa-agent/`), so Python can import `shared` and `agents`:

```bash
pip install -r requirements.txt
python -m pytest tests                                           # offline, no login needed
python validate_output.py requirements/discount.json out.json    # W8 D5 section 5 (exits 1)
python run_agent.py --fake                                       # whole batch offline, scripted model
python run_agent.py                                              # whole batch live, with Claude Code
```

**Fake or live.** `--fake` uses [`fake_llm.py`](fake_llm.py): instant, free, and the same
output every time, including two deliberate mistakes for validation to catch. Without
`--fake`, each story is one `claude -p` call (a few seconds each, on your Claude Code
login). Set `LLM_VERBOSE=1` to see each call as it happens.

| File | What it is | Lesson |
|---|---|---|
| `agents/test_case_designer/instructions.md`, `prompt_template.txt` | Instructions and template | D4 §2–3, D5 §1–2 |
| `agents/test_case_designer/*.schema.json` | Input and output contracts | D4 §4–5, D5 §3 |
| `agents/test_case_designer/validation.py` | Parse, schema check, business rules | D4 §6, D5 §4 |
| `agents/test_case_designer/samples/` | Known-good input/output pairs (happy path + vague story) | D4 §7 |
| `agents/test_case_designer/agent.py` | The pipeline | D5 §6 |
| `validate_output.py`, `out.json` | CLI validation script and a deliberately bad output | D5 §5 |
| `requirements/` | One requirement file per input partition | D5 §7 |
| `run_agent.py` | Batch runner; `--fake` for offline; writes `runs/<timestamp>-fake/` or `-live/`; stops with exit code 2 on a model error | D5 §7 |
| `fake_llm.py` | Scripted model for `--fake` (makes two typical mistakes on purpose) | D5 §7 |
| `check_progress.py` | Lists the steps a student has done (used in the starter) | D5 |
| `tests/test_agent.py` | Unit tests with a fake model | D5 §8 |
| `tests/test_samples.py`, `tests/test_scripts.py` | Sample guard; both scripts run with a scripted model | D4 §7, D5 §5–7 |
| `shared/llm.py` | `call_llm()` through Claude Code: a short, self-contained version of the repo's [`shared/llm.py`](../../../shared/llm.py), so this folder works anywhere you copy it | D5 step 3 |

**What was verified:** `python -m pytest tests` passes (10 tests), `validate_output.py` and
`run_agent.py --fake` print the lesson's output. The Claude Code wiring was tested with a stand-in
`claude` command. A **live run was not done** while preparing this folder: do one dry run before
class (`python ../../../scripts/check_llm.py`, then `python run_agent.py`).
