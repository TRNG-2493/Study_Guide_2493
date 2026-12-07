# shared/: the code every Week 11 day uses

The same two files as Week 10, unchanged: **you never edit them.** Every day folder finds this folder by looking upwards (`starter_path.py`), so keep the day folders inside your copied `week-11` folder.

| File | Purpose in one line | Full explanation |
|---|---|---|
| `llm.py` | `call_llm()`: sends a prompt to Claude Code (default) or Gemini (`LLM_PROVIDER=gemini`) and returns the text | [Week 9's shared README](../../../week-09/starter/shared/README.md#llmpy-the-model-call) |
| `fake_llm.py` | Pretend models for `--fake` runs and tests | [Week 10's shared README](../../../week-10/starter/shared/README.md#fake_llmpy-the-fake-models) |
| `__init__.py` | Empty: makes `shared` a Python package | |

## What Week 11 uses, and when

| Name | Where Week 11 uses it |
|---|---|
| `fake_llm` | Every `--fake` run and every test, as in Week 10: ShopBot's deterministic fake model. |
| `fake_llm_v2` | **Monday and Tuesday:** a simulated *new model version* that answers from the top passage only. `day1.py run --v2` and `python -m ci.evaluate --v2` use it to show a regression, and Tuesday's quality gate blocking it. |
| `call_llm` | ShopBot's `ask()` whenever `llm` is `None` (no `--fake`). In GitLab (Tuesday), `LLM_PROVIDER: gemini` makes the same call go to Gemini, with `GEMINI_API_KEY`. |
| `LLMError` | `ci/evaluate.py` turns it into exit code 2 ("the model couldn't be reached"); the `dayN.py` runners print "MODEL ERROR". |
| `fake_judge`, `fake_claims_judge` | Week 10's fake judges. Still in the day folders' Week 10 code, not used by Week 11's new files. |
