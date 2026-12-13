# shared/: the code every Week 11 day uses

The same files as Week 10, unchanged: **you never edit them.** Every day folder finds this folder by looking upwards (`starter_path.py`), so keep the day folders inside your copied `week-11` folder.

| File | Purpose in one line | Full explanation |
|---|---|---|
| `llm.py` | `call_llm()`: sends a prompt to Claude Code (default) or Gemini (`LLM_PROVIDER=gemini`) and returns the text | [Week 10's shared README](../../../week-10/starter/shared/README.md#llmpy-the-model-call) |
| `fake_llm.py` | Pretend models, used unless you add `--live` | [Week 10's shared README](../../../week-10/starter/shared/README.md#fake_llmpy-the-fake-models) |
| `__init__.py` | Empty: makes `shared` a Python package | |

## What Week 11 uses, and when

| Name | Where Week 11 uses it |
|---|---|
| `fake_llm` | Every command and every test unless you add `--live`: ShopBot's fake model, offline and the same every time. |
| `fake_llm_v2` | New this week (Week 10's `shared/` doesn't have it). **Monday and Tuesday:** a pretend *new model version* that answers from the top passage only. `--v2` uses it to show a regression (Monday), and the quality gate blocking it (Tuesday). |
| `call_llm` | ShopBot's `ask()` whenever `llm` is `None` (`--live`). In GitLab (Tuesday), `LLM_PROVIDER: gemini` sends the same call to Gemini, with `GEMINI_API_KEY`. |
| `LLMError` | Tuesday's `ci/evaluate.py` turns it into exit code 2 ("the model couldn't be reached"); the `dayN.py` runners print "MODEL ERROR". |
