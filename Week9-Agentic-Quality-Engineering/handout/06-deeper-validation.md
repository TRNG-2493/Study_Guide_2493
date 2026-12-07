# Week 09 · Lecture 06: Deeper Validation

**Topics:**

1. [Schema Validation](#topic-1)
2. [Contract Testing](#topic-2)
3. [Agent Output Validation](#topic-3)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Copy the whole **`starter/06-deeper-validation`** folder into your `week09` folder, **keeping its name**. It contains everything this lecture needs, including the finished Lecture 05 code.
> 2. Open the folder in VS Code and open a terminal (*Terminal → New Terminal*).
> 3. Install the JSON Schema library: `pip install jsonschema`.
> 4. Turn on Claude Code mode for this terminal: `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`).

---

## Today in One Picture

```text
   L01–02              L03–04                ★ L05–06              L07–08
 ┌───────────┐      ┌─────────────────────┐   ┌──────────────┐   ┌──────────────────┐
 │ CHAIN     │ ───► │ requirements → test │──►│ API testing  │──►│ CI/CD pipeline   │
 │ agents +  │      │ cases → Playwright  │   │ agent        │   │ + report agent   │
 │ gates     │      │ tests               │   │              │   │                  │
 └───────────┘      └─────────────────────┘   └──────────────┘   └──────────────────┘
                                              ★ you are here: checking deeper than values
```

Lecture 05 checked a few **values** in each response, and the **shape** of the agent's plan. Today you check three things those checks miss:

| Topic | Checks | Catches |
|---|---|---|
| 1. Schema validation | The **whole shape** of every response | A missing field, a wrong type, that no test case was looking at |
| 2. Contract testing | What each **consumer** of the API relies on | **Who** an API change breaks |
| 3. Agent output validation | Whether the agent's **expectations** are right | A plan that expects the API's bugs |

**Files you change today: 3,** each with one small **YOUR PART** block:

| File | Your part | Topic |
|---|---|---|
| `api_run.py` | Which schema checks a response: cart or error | Topic 1 |
| `verify_contracts.py` | Report a field a consumer reads that's missing | Topic 2 |
| `api_plan.py` | Two expectation checks: AO1 (error messages) and AO3 (a second coupon) | Topic 3 |

Everything else is ready-made: read it, don't change it.

---

## How to Use This Handout

**Every step tells you where to do it:**

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Read or edit a file in your lecture folder |
| 💻 **Terminal** | Terminal, inside the `06-deeper-validation` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

**Every topic has the same shape:** 💡 **The idea** · 🧠 **What's AI about this?** · ✏️ **Your part** · ▶️ **Run it** · ✅ **Check it**.

**Two new bug modes** for the mock API, on top of Lecture 05's `no_discount` and `second_coupon_allowed`:

| `MOCK_BUG` | The mock API… |
|---|---|
| `missing_coupon` | leaves the `coupon` field out of every cart |
| `total_as_number` | sends `total` as a number (`45.0`), not text (`"45.00"`) |

Set one with `$env:MOCK_BUG = "missing_coupon"` (Git Bash / macOS / Linux: `export MOCK_BUG=missing_coupon`); turn it off with `Remove-Item Env:MOCK_BUG` (`unset MOCK_BUG`).

### Your Lecture Folder

```text
06-deeper-validation/
├── api_run.py          ✏️ YOUR PART ×1   + the schema check RS3 (Topic 1)
├── verify_contracts.py ✏️ YOUR PART ×1   every consumer's contract, KEPT or BROKEN (Topic 2)
├── api_plan.py         ✏️ YOUR PART ×1   + checks on the agent's expectations (Topic 3)
│
├── schemas/cart.json, schemas/error.json   (ready-made)  the JSON Schemas for the two kinds of body
├── contracts/checkout-ui.json, contracts/email-receipt.json   (ready-made)  two consumers' contracts
├── designs/US-205-v2-api-plan.json   (ready-made)  the checked plan from Lecture 05
├── mock_api.py         (ready-made)  now with four bug modes
├── saved_replies_trouble/api_planner/   (ready-made)  a plan "copied from a buggy API"
│
├── api_spec.md, try_mock.py, plan_data.py, make_tests.py, requirements.py, chain.py, ...   (Lectures 01–05)
```

---

## Learning Objectives

By the end of this lecture you will be able to:

- Check every response against a **JSON Schema**, and say what that catches that value checks don't.
- Run **consumer contracts** against an API and say **who** a change breaks.
- Explain why an agent's output can have a perfect shape and still be **wrong**, and check its **expectations** against independent sources of truth.

---

<a id="topic-1"></a>

# Topic 1: Schema Validation

## 💡 The Idea

**Schema validation** checks that a response has the **shape** the specification promises: which fields must be there, what type each one is, and nothing extra. In Week 8 you read a JSON Schema by hand; today the `jsonschema` library checks every response against one automatically.

| Check | Asks |
|---|---|
| RS2 (Lecture 05) | "Is the total `"45.00"`?": only the fields a test case cares about |
| **RS3** (new) | "Is this a proper cart: `cart_id`, `subtotal`, `total`, `coupon`, all the right types, nothing else?" |

There are two schemas, one per kind of body: a 2xx response is a **cart** (`schemas/cart.json`), a 4xx response is an **error** (`schemas/error.json`). `additionalProperties: false` means "no fields other than these". And as in Week 8, a schema checks shape, not meaning: `"total": "99.00"` matches the schema even when it's wrong. You need both kinds of check.

## 🧠 What's AI About This?

- **The agent only checks what it thought of.** The API planner's `expect` names the fields it considered important, the total or the error. Nothing in its plan looks at `coupon`, so a missing `coupon` would pass every agent-planned check. The schema checks **every** field, whatever the agent thought of. It's a safety net under the agent's blind spots.
- **Schemas are the standard way to check any structured AI output.** The same library can check that an agent's JSON reply has the fields and types you asked for, the same job your gates have done by hand all week.

## Step 1 (✍️ Paper): Predict

Open `schemas/cart.json`. With `MOCK_BUG=missing_coupon`, the cart comes back without `coupon`. Lecture 05's checks look only at status, total and error. Which test cases would notice? Which keyword in the schema catches it?

## Step 2 (📝 Editor): Read the Schema Check in `api_run.py`

`api_run.py` now loads both schemas at the top, and `check_response` ends by adding the schema problems:

```python
    problems += schema_problems(body, response.status_code)
```

`schema_problems(body, status)` makes a checker for one schema with `Draft7Validator(schema)` (draft 7 is the version our schema files use) and returns **every** mismatch, as `RS3: ...`, using the library's own explanation, e.g. `'coupon' is a required property`.

(The bottom part of `api_run.py` is now inside `if __name__ == "__main__":`, so Topic 2 can import `send_all` from it without running the tests, as in Week 8, Lecture 09.)

## Step 3 (✏️ Your Part): Choose the Schema

Find **YOUR PART (Topic 1)** in `schema_problems`. Right now `schema = {}`: an empty schema accepts anything.

✏️ Replace it: if `status` is below 400 (a 2xx answer), use `CART_SCHEMA`; otherwise use `ERROR_SCHEMA`.

<details>
<summary><strong>👉 Answer</strong></summary>

```python
    if status < 400:
        schema = CART_SCHEMA                 # 2xx: a cart
    else:
        schema = ERROR_SCHEMA                # 4xx: an error
```

</details>

## Step 4 (💻 Terminal): ▶️ Run It, Then Both New Bug Modes

```bash
python api_run.py
```

Then run it with `MOCK_BUG` set to `missing_coupon`, then `total_as_number`. Turn the bug off at the end.

## ✅ Check It

These runs send the saved plan to the mock, with no AI call, so everyone sees exactly this.

**No bug:** all five PASS.

**`MOCK_BUG=missing_coupon`:**

```text
TC-205-01 | FAIL | RS3: 'coupon' is a required property
TC-205-02 | PASS | -
TC-205-03 | PASS | -
TC-205-04 | PASS | -
TC-205-05 | FAIL | RS3: 'coupon' is a required property
```

Only the schema caught it: the totals were right. (Before your part, all five PASS.)

**`MOCK_BUG=total_as_number`:** the other three PASS, and:

```text
TC-205-01 | FAIL | RS2: total is 45.0, expected '45.00'; RS3: 45.0 is not of type 'string'
TC-205-05 | FAIL | RS2: total is 90.0, expected '90.00'; RS3: 90.0 is not of type 'string'
```

Both checks fire, but RS3 says **why**: the type is wrong.

**Step 1 answer:** none of Lecture 05's checks would notice: no plan expects a `coupon` field. The schema's `required` list catches it.

## Your Turn

1. **(In class)** Why do TC-205-02, 03 and 04 still pass with `missing_coupon`? (Hint: which schema checks their responses?)
2. **(After class)** In a copy of `schemas/cart.json`, remove `"coupon"` from `required`. Run `missing_coupon` again with the copy in place. What does that tell you about who decides what "correct" means?
3. **(After class)** Add a field `"currency": "USD"` to the cart in a copy of `mock_api.py`. Which part of the schema rejects it?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `ModuleNotFoundError: No module named 'jsonschema'` | The library isn't installed | `pip install jsonschema` |
| RS3 on every 4xx response | The cart schema is used for errors | Check your `status < 400` line |
| Every response PASSes with a bug on | `schema = {}` is still there | Step 3 |

---

<a id="topic-2"></a>

# Topic 2: Contract Testing

## 💡 The Idea

A **contract** is a written list of what one **consumer** of an API relies on: the requests it sends, and the status and fields it reads from each response. Our Coupon API (the **provider**) has two consumers:

| Consumer | Reads |
|---|---|
| **checkout-ui**, the checkout page | `cart_id`, `total`, `error` |
| **email-receipt**, the receipt email | `cart_id`, `subtotal`, `coupon`, `total` |

**Contract testing** runs every contract against the API and reports, per consumer, **KEPT** or **BROKEN**. The same change can break one consumer and not another: removing `coupon` breaks the receipt, not the checkout page. A plain test suite doesn't tell you that. Contracts check what's there and its type, not business values: a wrong discount is a functional bug for Lecture 05's tests.

As a tester you know this from integration testing between teams: when the API changes, you want to know **who** to tell before it goes live, not after a customer's receipt is missing its coupon.

## 🧠 What's AI About This?

- **Contracts are written by the people who depend on the API, not by an agent.** An agent planning tests from the specification only knows what the spec says. It can't know that the email team prints the coupon. That knowledge comes from people, and a contract writes it down so code can check it.
- **When agents change code, contracts matter more.** If an AI coding assistant "tidies up" the API by removing a field it thinks nobody uses, a contract test catches it before any consumer is hurt.

## Step 1 (📝 Editor, then ✍️ Paper): Read the Contracts

Open both files in `contracts/`. For each consumer, list the fields it reads. Predict which consumer each bug mode breaks: `missing_coupon`, `total_as_number`, `no_discount`.

## Step 2 (📝 Editor): Read `verify_contracts.py`

- It **reuses** `send_all` from `api_run.py`, including its safety check.
- **`TYPES`** turns the contract's type names into Python types (`"string"` → `str`), so `isinstance(...)` can check them.
- **`check_interaction`**: **CT1** checks the status; **CT2** checks every field the consumer reads is there and has the right type. The type check is ready-made.
- The loop runs every interaction of every contract and prints one line per **consumer**.

## Step 3 (✏️ Your Part): Report a Missing Field

Find **YOUR PART (Topic 2)** inside `for field, type_name in interaction["fields"].items():`. Right now, a missing field crashes the type check below it with a `KeyError`.

✏️ Write it: if `field` is not in `body`, add `CT2: 'coupon' is missing`, then `continue` (go straight on to the next field, so the type check is skipped).

<details>
<summary><strong>👉 Answer</strong></summary>

```python
        if field not in body:
            problems.append(f"CT2: '{field}' is missing")
            continue                         # nothing more to check for this field
```

</details>

## Step 4 (💻 Terminal): ▶️ Verify, Then Try the Bug Modes

```bash
python verify_contracts.py
```

Then try `missing_coupon`, `total_as_number` and `no_discount`, and compare with your Step 1 predictions. Turn the bug off at the end.

## ✅ Check It

No AI is called here, so everyone sees exactly this.

**No bug:**

```text
checkout-ui | KEPT | -
email-receipt | KEPT | -
```

**`MOCK_BUG=missing_coupon`** (before your part: a `KeyError: 'coupon'` crash):

```text
checkout-ui | KEPT | -
email-receipt | BROKEN | apply SAVE10 to a $60.00 cart: CT2: 'coupon' is missing
```

**`MOCK_BUG=total_as_number`:**

```text
checkout-ui | BROKEN | create a $60.00 cart: CT2: 'total' is a float, expected a string; apply SAVE10 to a $60.00 cart: CT2: 'total' is a float, expected a string
email-receipt | BROKEN | apply SAVE10 to a $60.00 cart: CT2: 'total' is a float, expected a string
```

**`MOCK_BUG=no_discount`:** both KEPT. The shape is fine; the wrong total is a functional bug, which Lecture 05's tests catch.

## Your Turn

1. **(In class)** With `missing_coupon`, which team would you tell, and what would you tell them?
2. **(After class)** Write a third contract, `contracts/order-history.json`, for a page that reads a cart with `GET /carts/{cart_id}` and shows `subtotal` and `total`. Run the verification. Which bug modes break it?
3. **(After class)** A developer wants to rename `total` to `grand_total`. Using the contracts, explain who must agree before that change ships.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `KeyError: 'coupon'` | The missing-field check isn't there, or comes after the type check | Step 3: it goes first, with `continue` |
| `KeyError: 'fields'` | A contract you wrote has no `fields` | Every interaction needs `requests`, `status` and `fields` |
| Every contract BROKEN with CT1 | A bug mode is still on | `Remove-Item Env:MOCK_BUG` |

---

<a id="topic-3"></a>

# Topic 3: Agent Output Validation

## 💡 The Idea

**Agent output validation** checks whether what an agent produced is **right**, not just well-formed. Lecture 05's gate checked the plan's **shape**: one plan per test case, real endpoints, a cart first, a status to expect. But a plan that expects `"total": "50.00"` for SAVE10 on a $50.00 cart has a perfect shape and a wrong expectation.

So the plan's **expectations** are checked against **independent sources of truth**:

| Rule | Expectation | Checked against |
|---|---|---|
| **AO1** | The expected error message | The messages in the **specification** |
| **AO2** | The expected total | **US-205's rule**, worked out by our own code (as in Lecture 04) |
| **AO3** | The status when a second coupon is applied | The story: AC4 says it's rejected (409) |

Shape first, then meaning: the expectation checks run only after the shape gate passes, so they never trip over a broken plan.

## 🧠 What's AI About This?

- **An AI asked to "make the tests pass" will expect the bugs.** Imagine someone asked the agent to "plan tests that pass against the current API", and the API had bugs. It would happily expect the bugs: every shape check passes, every test passes, and the bugs are hidden for ever. An agent optimises for what you asked, not for what you meant.
- **Never take expectations from the system under test.** If expectations come from what the API does today, a test can only ever confirm today's behaviour, bugs included. They must come from the specification and the story, the same rule as Lecture 04's oracle.
- **This is the week's most important check.** Every gate so far mostly checked the **form** of an agent's answer. AO1–AO3 check its **content** against the truth. That's what turns "the agent produced something" into "the agent produced something right".

## Step 1 (✍️ Paper): Review a Copied Plan

The practice-mode plan was "copied from a buggy API". These are its expectations:

| Test case | Expects |
|---|---|
| TC-205-01 (SAVE10, $50.00) | status 200, total `"50.00"` |
| TC-205-02 (SAVE10, $49.99) | status 400, error `"Spend more to use SAVE10"` |
| TC-205-04 (SAVE10, then WELCOME5, $60.00) | status 200, total `"54.00"` |

Which expectations are wrong, and what's the right value for each?

## Step 2 (📝 Editor): Read the New Parts of `api_plan.py`

- **`SPEC_ERRORS`**, below `ENDPOINTS`: the specification's list of error messages, written out once.
- **`rule_total(plan)`**: US-205's rule again (the same as your oracle in `plan_data.py`), applied to the plan's **own** requests: the subtotal from the first request, and the codes from the coupon requests, in order.
- **`check_expectations(plans)`**: one check per AO rule. For each plan, `expect` is its expectation and `coupons` is its list of coupon requests. **AO2** is ready-made:

```python
        if "total" in expect and expect["total"] != rule_total(plan):
            problems.append(f"AO2: {plan['tc_id']} expects total {expect['total']}, the rule gives {rule_total(plan)}")
```

- At the bottom, `if not problems: problems = check_expectations(plans)`: meaning is checked only after shape.

## Step 3 (✏️ Your Part): Write AO1 and AO3

Find the two **YOUR PART (Topic 3)** blocks in `check_expectations`.

✏️ **AO1:** if `"error"` is in `expect` and `expect["error"]` is **not in** `SPEC_ERRORS`, add `AO1: TC-205-02 expects the error 'Spend more to use SAVE10', which isn't in the spec`.

✏️ **AO3:** if the plan applies more than one coupon (`len(coupons) > 1`) and `expect["status"]` isn't `409`, add `AO3: TC-205-04 applies 2 coupons but expects status 200, not 409`.

<details>
<summary><strong>👉 Answer</strong></summary>

```python
        if "error" in expect and expect["error"] not in SPEC_ERRORS:
            problems.append(f"AO1: {plan['tc_id']} expects the error {expect['error']!r}, which isn't in the spec")
```

```python
        if len(coupons) > 1 and expect["status"] != 409:
            problems.append(f"AO3: {plan['tc_id']} applies {len(coupons)} coupons but expects status {expect['status']}, not 409")
```

</details>

## Step 4 (💻 Terminal): ▶️ Run It, Then Practice Mode

```bash
python api_plan.py
```

Then run it in practice mode (`$env:AI_OFFLINE = "trouble"`), compare with your Step 1 answer, and switch back.

## ✅ Check It

**What to look for (Claude Code):** the same five plan lines as in Lecture 05. A real planner usually expects the right values; if your run says `FAILED | api plan: AO...`, read it carefully: the agent really did expect something wrong, and the check just caught it.

**Practice mode, exactly:**

```text
US-205 | FAILED | api plan: AO2: TC-205-01 expects total 50.00, the rule gives 45.00; AO1: TC-205-02 expects the error 'Spend more to use SAVE10', which isn't in the spec; AO3: TC-205-04 applies 2 coupons but expects status 200, not 409
```

All three wrong expectations are caught, although the plan passes RQ1–RQ4. (Before your part, only AO2 is reported.)

**Step 1 answer:** TC-205-01 should expect `"45.00"`; TC-205-02's error should be `"Spend $50.00 to use SAVE10"`; TC-205-04 should expect status **409** ("Only one coupon per order").

## Your Turn

1. **(In class)** If this copied plan had been run against an API with the `no_discount` and `second_coupon_allowed` bugs, what would the results have said? Why is that dangerous?
2. **(After class)** `rule_total` is now written twice (here and in `plan_data.py`). What could go wrong when US-205's rule changes? How would you avoid it?
3. **(After class)** Add AO4: when a plan expects status 200 or 201, it must not also expect an `error`.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `KeyError: 'body'` in `rule_total` | A request in the plan has no body | The shape gate should catch that first; check the `if not problems:` line |
| Practice mode shows RQ problems, not AO | You're in the Lecture 05 folder | Run it in the `06-deeper-validation` folder |
| Every test case shows `WAITING` | Claude Code mode is off in this terminal | `$env:AI_CLAUDE_CODE = "1"`, then run again |

---

## Lecture Wrap-Up: Quick Check

1. What does a schema check catch that Lecture 05's value checks missed? Why does that matter when an agent chose what to check?
2. Why are there two schemas, and how does the code choose between them?
3. What is a consumer contract? Name our two consumers and one field each reads.
4. Why did `missing_coupon` break one contract and not the other?
5. A plan passes RQ1–RQ4. Why might it still be wrong?
6. Where must expected values come from, and where must they never come from?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Problems in fields no test case was looking at, such as a missing `coupon` field or a total of the wrong type. The agent only checks the fields it thought of; the schema checks every field.
2. A 2xx response is a cart and a 4xx response is an error, and they have different shapes. `status < 400` picks the cart schema, otherwise the error schema.
3. A written list of what one consumer of the API relies on. The checkout page reads `total` (and `error`); the receipt email reads `subtotal`, `coupon` and `total`.
4. Only the receipt email reads `coupon`. The checkout page's contract doesn't mention it.
5. RQ1–RQ4 check only the plan's shape. Its **expectations** can still be wrong, e.g. copied from a buggy API by an agent asked to make the tests pass.
6. From independent sources: the specification and the story's rules. Never from the system being tested.

</details>

**Finished files** for this lecture are in `solutions/06-deeper-validation/`. Compare them with yours after class.

---

## Glossary

| Term | Meaning |
|---|---|
| **JSON Schema** | A machine-readable description of what valid JSON looks like |
| **Schema validation** | Checking every response against its schema (rule RS3) |
| **Consumer** | A program or team that uses an API, e.g. the checkout page |
| **Provider** | The API being used, here the Coupon API |
| **Contract** | What one consumer relies on: requests, statuses and fields |
| **KEPT / BROKEN** | Whether the provider still gives a consumer everything in its contract |
| **Agent output validation** | Checking that what an agent produced is **right**, not just well-formed |
| **Independent source of truth** | Where expected values may come from: the specification and the story, never the system under test |

## Summary

- **Schema validation** checks the full shape of every response, a safety net under the fields an agent didn't think to check.
- **Contract testing** checks the API against what each consumer, written down by people, relies on, and shows **who** a change breaks.
- **Agent output validation** checks the plan's **expectations** against the specification and the story's rules. An agent asked to make tests pass will expect the bugs; this is what catches it.
- Next lecture: running the agents and all these tests **automatically in a CI/CD pipeline** on every change.
