# Week 8 Day 5 starter: the test case designer agent

Your starting point for [Week 8 Day 5](../../../day-5-building-a-first-qa-agent.md).
Some files are ready to use. The nine files you write contain only a TODO line:
replace the **whole** file with the code from the lesson step it names.

## 1. Copy this folder to your own workspace

So the original stays clean if you want to start over. In PowerShell, from the course folder:

```powershell
mkdir $HOME\qa-course -Force
Copy-Item -Recurse week-08\starter\day-5\qa-agent $HOME\qa-course\qa-agent
cd $HOME\qa-course\qa-agent
```

macOS / Linux / Git Bash: `mkdir -p ~/qa-course && cp -r week-08/starter/day-5/qa-agent ~/qa-course/qa-agent && cd ~/qa-course/qa-agent`

Run every command from inside `qa-agent`.

## 2. Install and check

```text
pip install -r requirements.txt
python check_progress.py
```

`check_progress.py` lists every step, marks the ones you have finished, and tells you what to do next.
Run it as often as you like.

## Files

| You write (TODO now) | Step | Provided, ready to use | What it is |
|---|---|---|---|
| `agents/test_case_designer/instructions.md` | 4 | `requirements.txt` | Python packages |
| `agents/test_case_designer/prompt_template.txt` | 5 | `shared/llm.py` | `call_llm()`: the Claude Code call |
| `agents/test_case_designer/input.schema.json` | 6 | `__init__.py` files | make the folders Python packages |
| `agents/test_case_designer/output.schema.json` | 7 | `requirements/*.json`, `out.json` | stories and a bad output to test with |
| `agents/test_case_designer/validation.py` | 9 | `fake_llm.py` | scripted model for `--fake` runs |
| `validate_output.py` | 10 | `agents/test_case_designer/samples/` | known-good input/output pairs |
| `agents/test_case_designer/agent.py` | 12 | `tests/test_samples.py` | checks the samples |
| `run_agent.py` | 15 | `check_progress.py` | shows your progress |
| `tests/test_agent.py` | 16 | | |

Stuck? The finished project is in [`examples/week-08/qa-agent/`](../../../../examples/week-08/qa-agent/): compare your file with it.
