# Lecture 04 Starter: From Test Cases to Executable Tests

This folder is everything you need for Lecture 04. Copy the whole folder into your `week09` folder, **keeping its name**, and open it in VS Code. It starts from the finished Lecture 03 code, plus US-205's version 2 design.

**You change 2 files:** `plan_data.py` and `make_tests.py`. Each has blocks marked `YOUR PART`; the handout tells you what to write. Every other file is ready-made: read it, don't change it.

You also need pytest-playwright (Week 4): `pip install pytest-playwright`, then `playwright install chromium`.

## What Today Adds

```text
designs/US-205-v2.json ──► TestDataPlanner ──► gate: our own rule ──► ScriptWriter ──► gate: PW1–PW5 ──► tests/test_us_205.py ──► pytest
```

## Files You Change

| File | What it does | Your part | Topic |
|---|---|---|---|
| `plan_data.py` | Asks the data planner for exact data for US-205's five test cases, checks it (D1 one row each, D4 the right total) and saves `runs/US-205/2-data-v2.json` | `expected_total()`: the discount rule (the **oracle**) | Topic 1 |
| `make_tests.py` | Asks the script writer for one Playwright test per test case, checks the code, and writes every checked test into `tests/test_us_205.py` | `check_script()`: rules PW3 (no CSS/XPath) and PW5 (no fixed waits) | Topic 2 |
| | | The traceability comment above each test | Topic 3 |

Until you fill them in: the data gate rejects every discounted total (the oracle has no discount); a script with `#coupon` and `time.sleep` passes the gate; the tests have no comments.

## Ready-Made Files

| File / folder | What it is | Used in |
|---|---|---|
| `designs/US-205-v2.json` | US-205's five test cases from Lecture 03 (kept outside `runs/`, because `test_chain.py` clears `runs/`) | All topics |
| `data_planner.md` | TestDataPlanner's instructions: rules D1–D5 | Topic 1 |
| `script_writer.md` | ScriptWriter's instructions: rules PW1–PW6 | Topic 2 |
| `locators.json` | The locator map: how to find the coupon box, Apply button, message and total | Topic 2 |
| `shop/cart.html` | The shop's cart page (open it with `?subtotal=50.00`) | Topics 2, 3 |
| `tests/conftest.py` | Gives each test `shop_url`, the address of `shop/cart.html` | Topic 3 |
| `agents.py` | Loads every agent's instructions (now also `DATA_PLANNER`, `SCRIPT_WRITER`, `LOCATORS`); `python_code(reply)` keeps only the code in a reply's ```python block | All topics |
| `saved_replies/data_planner/`, `saved_replies/script_writer/` | Offline answers for today's agents | All topics |
| `saved_replies_trouble/` | Practice mode: TC-205-01's total given as $44.00; TC-205-02's script with `#coupon` and `time.sleep` | Demos |
| `requirements.py`, `coverage.py`, `chain.py`, `retry.py`, `test_chain.py`, `ingest.py`, ... | The finished Lectures 01–03 code | — |

## Files That Appear When You Run

| File / folder | What's in it |
|---|---|
| `runs/US-205/2-data-v2.json` | The checked test data |
| `tests/test_us_205.py` | The generated Playwright tests. Never edit by hand: generate it again |
| `replies/`, `prompts/` | As before |

## Running It

```bash
python plan_data.py          # Topic 1
python make_tests.py         # Topics 2 and 3
python -m pytest -v tests    # Topic 3
```

Modes as before: Claude Code (`AI_CLAUDE_CODE`) is the main way; offline (`AI_OFFLINE=1`) matches the handout exactly; practice (`AI_OFFLINE=trouble`) for the demos.

Stuck? The finished files are in `solutions/04-from-test-cases-to-executable-tests/`, with a README on what they achieve.
