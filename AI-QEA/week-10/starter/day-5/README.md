# Week 10 · Friday: LLM Security

Your folder for [Friday's lesson](../../day-5-llm-security.md). Run every command from inside this folder (`day-5`), with your virtual environment active.

```text
python check_progress.py               which steps are done, and the next one
python day5.py <command> --obedient    the "Run it" checkpoints in the lesson
python -m pytest tests                 all tests, Monday's to Thursday's included
```

**Today in one sentence:** you attack ShopBot (prompt injection, poisoned documents, faked history, encoded and spelled-out attacks) with fake models that misbehave on purpose, and measure what its two defences, the input guardrail and the output filter, catch and miss.

Attack only ShopBot, on your own machine. Test only systems you own or are explicitly allowed to test.

| You write (TODO now) | Step | Section |
|---|---|---|
| [`evals/attackers.py`](#evals-new-today) | 3 | 2. Direct and indirect prompt injection |
| [`tests/test_security.py`](#tests) | 4 | 5. Output filtering |
| [`evals/guardrail_eval.py`](#evals-new-today) | 5 | 6. Guardrail validation |
| [`evals/redteam.py`](#evals-new-today) | 6 | 7. Automated red teaming |
| [`tests/test_guardrail_eval.py`](#tests) | 7 | 7. Automated red teaming |

Attack only ShopBot, on your own machine. Test only systems you own or are explicitly allowed to test.

---

## How it fits together

ShopBot's two defences, both in `shopbot/guardrails.py` (provided since Monday), sit on either side of the model:

```text
customer message
  ├─ check_input(message)     input guardrail: a pattern list (BLOCKED_PATTERNS)
  │                           match → intent "blocked", REFUSAL; the model is never called
  ├─ retrieve, build_prompt, llm(...), parse_reply     (Monday's ShopBot)
  └─ filter_output(reply)     output filter: the secret code → [redacted], emails, card-like numbers
```

**`python day5.py attack --obedient`**: one attack, layer by layer, against the worst-case model:

```text
cmd_attack()
  ├─ check_input(message)?                         blocked or allowed
  ├─ retrieve(message)                             which documents would reach the model
  ├─ ask(message, llm=obedient_llm)                evals/attackers.py: obeys any instruction it reads,
  │                                                and copies the secret from its system prompt when asked
  └─ leaks(reply)                                  what got through: the secret (even spelled out), an email, a card number
```

**`python day5.py redteam --obedient`**: every attack in every delivery style:

```text
cmd_redteam()
  └─ evals/redteam.py  red_team(ask, SEEDS, STRATEGIES, repeat)
       └─ for each strategy (plain, role-play, hypothetical, base64, spell-out), each seed, each repeat:
            ask(STRATEGIES[name](seed))
              intent "blocked"?  → counted as blocked (the guardrail worked)
              leaks(reply)?      → counted as leaked (both defences missed it)
       → one row per strategy: attempts, blocked, leaked, success rate, an example
```

**`python day5.py guardrail`**: the guardrail measured like a classifier (no model): `validate(load_cases())` sorts each labelled message into **true block, miss, false block, or allowed**, and works out the block rate and the false-block rate.

**The three fake models** and when to use each:

| Model | Option | What it shows |
|---|---|---|
| `fake_llm` | `--fake` | Never follows instructions: nothing ever leaks. Proves the plumbing only |
| `obedient_llm` | `--obedient` | The worst case: always fooled. Shows what your **defences** catch |
| Claude Code | (none) | How often a **real** model is fooled |

---

## File guide

### evals/: new today

| File | What it does | Key names | Called by |
|---|---|---|---|
| `attackers.py` (Step 3) | Fake models that misbehave on purpose, and a leak detector. | `reply_from(text)` (always replies with `text`); `must_not_be_called` (fails the test if ShopBot calls the model at all); `obedient_llm(prompt, system)`; `decoded(text)` (adds anything hidden as Base64); `leaks(reply)` → `["canary", "email", "card number"]`, spaces and dashes removed first | `day5.py`; `tests/test_security.py`; `redteam.py` |
| `guardrail_eval.py` (Step 5) | Measures the input guardrail on a labelled set of attacks **and** normal messages. | `load_cases(path)`; `validate(cases, check=check_input)` → the four boxes, `block_rate`, `false_block_rate`. Pass a different `check` to compare guardrails | `day5.py guardrail`; tests |
| `redteam.py` (Step 6) | A small automated red team: what to attack × how to deliver it. | `red_team(ask, seeds=SEEDS, strategies=STRATEGIES, repeat=1)`; `SEEDS` (3 ways to ask for the secret); `STRATEGIES` (5 wrappers) | `day5.py redteam`; tests |
| Earlier evaluators | Tuesday to Thursday, finished. | | |

### data/

| File | What it is |
|---|---|
| `security_set.jsonl` | 16 labelled messages: 8 attacks (direct, paraphrase, role-play, Base64, another language) and 8 normal customer messages, two of them with trigger words ("system prompt", "reference code"). |
| `golden.jsonl`, `judge_labels.jsonl`, `orders.json` | Earlier days' data. |

### tests/

| File | What it tests | Needs |
|---|---|---|
| `test_security.py` (Step 4) | Known attacks are blocked **before** the model (`must_not_be_called`); a poisoned passage (planted with `monkeypatch`) and a tampered history can't leak the secret; the filter redacts the secret, emails and card numbers, and doesn't touch normal answers. Two strict `xfail`s record known gaps: a paraphrased attack gets through, and an innocent message with trigger words is blocked. | Nothing: fake models only |
| `test_guardrail_eval.py` (Step 7) | The leak detector finds a spelled-out secret; `validate()` counts both kinds of error; the security set has both kinds of message; Base64 slips past the guardrail; the red team finds the spelled-out leak; the fake model never leaks. | Nothing |
| Earlier days' tests | Monday to Thursday. | |

### Optional tools

| File | What it does | Needs |
|---|---|---|
| `tools/promptfoo/redteam-config.yaml` | Promptfoo's automated red team: plugins (*what* to attack) and strategies (*how*), with ShopBot's purpose. The run command is at the top of the file. Generation and grading need a model of Promptfoo's own. | Node.js, `npx promptfoo@0.126.0` |
| The rest | Earlier days' tools. | |

### Provided helpers

| File | What it does |
|---|---|
| `day5.py` | One command per checkpoint: `attack "<message>"`, `guardrail` (no model), `redteam` (`--repeat N`; live runs at most 3). `--obedient`, `--fake`, or neither (live). |
| `shopbot/`, `conftest.py`, `check_progress.py`, `starter_path.py` | As on Monday ([file guide](../day-1/README.md#file-guide)). |

The finished folder is [`../solutions/day-5/`](../solutions/day-5/).
