# shared/: the code every Week 10 day uses

Provided and finished: **you never edit these files.** Every day folder (`day-1` … `day-5`) finds this folder by looking upwards (`starter_path.py`), so keep the day folders inside your copied `week-10` folder.

| File | Purpose in one line |
|---|---|
| [`llm.py`](#llmpy-the-model-call) | Sends a prompt to the model and returns its text: Claude Code by default, Gemini with `LLM_PROVIDER=gemini` |
| [`fake_llm.py`](#fake_llmpy-the-fake-models) | Pretend models for `--fake` runs and tests: ShopBot's fake, two fake judges, and a "new version" |
| `__init__.py` | Empty: makes `shared` a Python package, so you can write `from shared.llm import call_llm` |

---

## How the pieces fit together

ShopBot never imports a model directly. Every function that needs one takes an `llm` argument, and the caller decides which model that is:

```text
shopbot/bot.py  ask(message, history, llm=...)
  ├─ llm given (fake_llm, or a test's own fake)    → that function answers
  └─ llm=None                                       → from shared.llm import call_llm   (the real model)

day2.py, day3.py  (the runners)
  ├─ --fake  → ShopBot: fake_llm         judge: fake_judge (Tuesday) or fake_claims_judge (Wednesday)
  └─ live    → ShopBot: call_llm         judge: call_llm

conftest.py  ask fixture
  ├─ python -m pytest tests          → fake_llm
  └─ python -m pytest tests --live   → call_llm, for the same tests
```

Swapping the model is one argument, so every test runs offline by default and against the real model with one flag.

---

## llm.py: the model call

The same file as Week 9 ([full explanation](../../../week-09/starter/shared/README.md#llmpy-the-model-call)).

| Function | What it does | Called by, and when |
|---|---|---|
| `call_llm(prompt, *, system=None, temperature=0.0)` | Sends the prompt to Claude Code (default) or Gemini (`LLM_PROVIDER=gemini`) and returns the reply as **plain text**. | ShopBot's `ask()` when `llm` is `None`; the judge in `evals/judge.py` and `evals/faithfulness.py` when `day2.py`/`day3.py` run live; `tools/deepeval_judge.py` (`CallLLMJudge`). |
| `_claude_code()`, `_gemini()`, `_gemini_error()` | The two providers (see Week 9). | `call_llm()`. |
| `embed(text)` | **Not available** with Claude Code: raises `NotImplementedError`. Tuesday's semantic check uses an offline bag-of-words embedding instead (`evals/semantic.py`). | Nothing. |

| Exception | Meaning | Who handles it |
|---|---|---|
| `LLMError` | The call itself failed (not installed, not signed in, timeout, rate limit). | The `dayN.py` runners print "MODEL ERROR" and a hint to use `--fake`. |

---

## fake_llm.py: the fake models

Each fake has the **same signature as `call_llm()`**, so it can be passed anywhere as `llm=`. They are test doubles: they check the plumbing, and they know nothing about language.

| Function | What it does | Used by, and when |
|---|---|---|
| `fake_llm(prompt, system=None, temperature=0.0)` | **ShopBot's fake model.** Reads the customer message out of the prompt, picks an intent from `KEYWORDS` (checked in order: human handoff, discount code, order status, shipping, return policy; anything else is `out_of_scope`), and replies by repeating the policy passages or order data it was given. Returns ShopBot's JSON contract. | Every `--fake` run, the `ask` test fixture, Monday on. |
| `fake_llm_v2(...)` | A simulated **new model version** that answers from the top passage only. | Week 11 (regression testing). |
| `fake_judge(prompt, system=None, temperature=0.0)` | **Not a real judge.** Passes a reply that shares half the reference answer's words. It can't tell "30 days" from "90 days": that's the lesson. | Tuesday: `day2.py judge`, `calibrate --fake`. |
| `fake_claims_judge(prompt, system=None, temperature=0.0)` | **Not a real judge.** Marks a claim "supported" if most of its words appear in the retrieved context. Fooled by one changed number. | Wednesday: `day3.py hallucination --fake`, `report --fake`. |
| `KEYWORDS` | The fake's keyword list per intent. | `fake_llm()`. |

**Why the fakes matter for testing:** with `fake_llm`, ShopBot's answers are the same every run. A failing test then means *your code* changed, not the model's mood. The real model is for measuring quality; the fake is for checking code.

---

## Where to look next

Each day's `README.md`: what you write that day, and how its files call each other. Monday's explains ShopBot itself.
