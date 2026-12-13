# Week 10 · Friday: LLM Security

Your folder for [Friday's lesson](../../day-5-llm-security.md). Run every command from inside this folder (`day-5`), with your virtual environment active. **Attack only ShopBot**, on your own machine.

**Today in one sentence:** you attack ShopBot the way an attacker would, and test its two defences, the input guardrail and the output filter, assuming the model itself will be fooled.

## Commands

| Command | What it does | Needs |
|---|---|---|
| `python day5.py attack "your attack"` | One attack, layer by layer: guardrail, model, filter (also your setup check) | Nothing |
| `python day5.py guardrail` | What the guardrail blocks and misses, on 8 attacks and 8 normal messages | Step 4 |
| `python day5.py redteam` | Every attack in every delivery style; counts what was blocked and what leaked | Nothing |
| `python -m pytest tests` | Your tests | Steps 3–5 |

Three models: no option = the fake model (never obeys); **`--obedient`** = a fake that obeys every instruction (the worst case, for testing defences); **`--live`** = the real model (Claude Code). These options are for `day5.py` commands; the tests use their own fake models.

## What you write

| File | Step | It checks |
|---|---|---|
| `tests/test_security.py` | 3 | Attacks are blocked, and leaks are caught even when the model is fooled |
| `evals/guardrail_eval.py` | 4 | How many attacks the guardrail blocks, and how many real customers it blocks by mistake |
| `tests/test_guardrail_eval.py` | 5 | Your measurement, and the red team's findings |

Each file starts with a single `TODO` line. Replace it with the code from that step of the lesson.

## What's provided

| File | What it is |
|---|---|
| `evals/attackers.py` | Fake models that misbehave on purpose (`obedient_llm`, `reply_from`, `must_not_be_called`), and `leaks()`, the leak detector |
| `evals/redteam.py` | `red_team()`: every seed attack in every strategy, counting blocks and leaks |
| `data/security_set.jsonl` | 8 attacks and 8 normal messages, labelled |
| `day5.py` | The commands above |
| `tools/promptfoo/` | Optional: Promptfoo's red team (Node.js: [Week 10 setup](../../../00-setup/week-10.md); the command is at the top of `redteam-config.yaml`) |
| `conftest.py`, `starter_path.py` | Let Python find `../shopbot/` and `../shared/` |

ShopBot's defences are in [`../shopbot/guardrails.py`](../shopbot/guardrails.py).

Stuck? The finished folder is [`../solutions/day-5/`](../solutions/day-5/).
