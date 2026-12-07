# Contract Testing

> **Goes with:** Lecture 06 (*Deeper Validation*), Topic 2, handout `06-deeper-validation.md`. **Folder:** `week09/06-deeper-validation/`. **Files:** `verify_contracts.py` (built in the lecture); `contracts/checkout-ui.json`, `contracts/email-receipt.json`, `mock_api.py` (starter); `contract_matrix_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** the provider–consumer gap that contract testing closes.
- **Read** a consumer contract and say what it promises and what it doesn't.
- **Explain** how `verify_contracts.py` reports each consumer as KEPT or BROKEN.
- **Compare** value checks, schemas and contracts, and say what each one alone catches.
- **Plan** a breaking change so that no consumer breaks.

## Why This Matters

The Coupon API doesn't exist for its own sake. Other programs call it: the **checkout page** shows the total and any error; the **receipt email** prints the subtotal, the coupon and the total. They're built by different teams, deployed at different times.

Now a developer on the API team removes the `coupon` field ("nothing uses it"). Their own tests pass. The checkout page is fine. The receipt email starts printing blank coupon lines, and the API team never knew the email team depended on that field. The gap isn't a bug in either program. It's a missing **agreement** between them. Contract testing writes that agreement down and checks it on every change.

## The Concept

### 1. Provider, consumer and the gap between them

- The **provider** is the API: here, the Coupon API (`mock_api.py`).
- A **consumer** is a program that calls it: `checkout-ui` and `email-receipt`.

The provider's tests check that the API does what **it** thinks it should. Each consumer's tests check its own code, usually against a pretend provider. Neither checks that the two still **fit**. That gap is where "it worked on both sides" outages happen.

**Analogy: a plug and a socket.** The socket maker tests the socket; the lamp maker tests the plug. If the socket maker changes the pin spacing, both still pass their own tests, and no lamp works. A written standard that both sides check against prevents it.

### 2. What a consumer contract is

A **contract** is a written list of what one consumer relies on: the requests it sends, and the status and fields it reads from each response. The consumer writes it, because only the consumer knows what it uses. Here's the receipt's whole contract:

```json
{
  "consumer": "email-receipt",
  "provider": "coupon-api",
  "note": "The receipt email prints the subtotal, the coupon used and the total.",
  "interactions": [
    {"description": "apply SAVE10 to a $60.00 cart",
     "requests": [{"method": "POST", "path": "/carts", "body": {"subtotal": "60.00"}},
                  {"method": "POST", "path": "/carts/{cart_id}/coupon", "body": {"code": "SAVE10"}}],
     "status": 200,
     "fields": {"cart_id": "string", "subtotal": "string", "total": "string", "coupon": "string"}}
  ]
}
```

Each **interaction** is the same request format as an API plan (so `send_all` can send it), plus the status and the **fields** the consumer reads, with their types. The checkout page's contract has three interactions and never mentions `coupon`, because the checkout page doesn't read it.

### 3. Verifying the provider

`verify_contracts.py` sends every interaction and checks it:

```python
def check_interaction(interaction, response):
    """Contract rules: CT1 (the status) and CT2 (every field the consumer reads, with the right type)."""
    problems = []
    if response.status_code != interaction["status"]:
        problems.append(f"CT1: status {response.status_code}, expected {interaction['status']}")
    body = response.json()
    for field, type_name in interaction["fields"].items():
        if field not in body:
            problems.append(f"CT2: '{field}' is missing")
        elif not isinstance(body[field], TYPES[type_name]):
            problems.append(f"CT2: '{field}' is a {type(body[field]).__name__}, expected a {type_name}")
    return problems
```

It reuses `send_all` from `api_run.py`, allow-list and all. (That's why `api_run.py`'s run code moved inside `if __name__ == "__main__":`: importing it must not run the tests.) It prints one line per **consumer**, not per test:

```text
MOCK_BUG=missing_coupon
checkout-ui | KEPT | -
email-receipt | BROKEN | apply SAVE10 to a $60.00 cart: CT2: 'coupon' is missing
```

That one line answers the question a plain test suite can't: **who** does this change break?

### 4. Contracts are deliberately loose

CT2 checks that a field is **there** and has the **right type**. It doesn't check its **value**: `"total": "99.00"` keeps the contract. With `no_discount`, both contracts are KEPT. That's by design. If contracts checked business values, they'd become a second set of functional tests, owned by consumers, breaking whenever a business rule changed. Contracts stay loose so they fail only when a consumer would actually **break**.

The same looseness means an extra field is fine. In a test, adding `"currency": "USD"` to every cart failed the strict schema (lesson 05) but kept both contracts. A contract only lists what the consumer reads; anything else is ignored.

### 5. Three checks side by side

These are the results from class and from tests of the same folder:

| Change | Values (RS1–RS2) | Schema (RS3) | Contracts (CT) |
|---|---|---|---|
| `no_discount` | FAIL | pass | KEPT |
| `second_coupon_allowed` | FAIL | pass | KEPT |
| `missing_coupon` | pass | FAIL | email-receipt BROKEN |
| `total_as_number` | FAIL | FAIL | both BROKEN |
| `total` renamed `grand_total` | FAIL | FAIL | both BROKEN |
| `currency` added | pass | FAIL | KEPT |

No column catches everything, and no column is redundant. Only values see the **rule** bugs. Only the schema sees **every** shape change. Only contracts say **who** is affected, and only they correctly stay quiet about the harmless `currency` addition. That's why a team runs all three.

### 6. Reading a contract failure

**An illustrative scenario** (invented for this course): the API team's pipeline goes red with one line:

```text
email-receipt | BROKEN | apply SAVE10 to a $60.00 cart: CT2: 'coupon' is missing
```

Read it like a tester: **which consumer?** The receipt, not checkout, so shoppers at checkout are fine. **Which interaction?** A successful coupon. **Which rule?** CT2, missing, not malformed: someone removed or renamed `coupon`. **Intended?** Look at the change that triggered the run. **Who acts?** The provider team: the contract is the consumer's statement of need, and the provider's change broke it. Notice what you didn't need: the email system, a browser, or anyone from the receipt team. One line was enough to decide.

### 7. Who owns what

- **The consumer team owns its contract.** When the receipt starts reading a new field, its team adds the field to its contract **first**. In a test, adding `"discount": "string"` to the receipt's contract made it BROKEN at once (`'discount' is missing`), which is the right signal: the provider doesn't offer it yet, so the teams must talk.
- **The provider team runs every contract** on every change. A broken contract blocks the change until the teams agree.
- **The contract files live where both can reach them**: a shared folder in a small team, or a dedicated service (Pact calls it a **broker**) in a larger one.

### 8. Breaking changes without breaking anyone

Renaming `total` to `grand_total` breaks both consumers if done in one step. Done as a sequence, it breaks nobody:

1. **Add** `grand_total` alongside `total`. Every contract is still KEPT (an additive change).
2. **Migrate**: each consumer switches to `grand_total` and updates its contract.
3. **Remove** `total` when no contract reads it any more. Every contract is still KEPT.

It builds on Monday's habit for handoff formats, "prefer adding to renaming": add first, and remove only when nobody reads the old field. Here it's applied between teams.

### 9. Both sides use the same file

The contract also helps the **consumer's** own tests. If the checkout team's pretend API is built **from the contract**, then their tests ("does the page work if the API answers like this?") and the provider's verification ("does the API really answer like this?") check the same file from opposite ends. When both pass, the two programs fit, without ever being tested together. That's how tools like Pact work.

### 10. Agents and contracts

Contracts fit agentic QE in two directions:

- **An agent can draft a contract** by reading a consumer's code and listing the fields it reads. Review the draft: it may list fields the code mentions but never uses, or miss a field read through a helper in another file.
- **Agents have contracts too.** On Tuesday, `make_tests.py` read each test case's `id`, `title` and `ac_ids`; the data planner read its steps and expected result. Writing down which fields each agent reads, and checking every change to the designer's output against those lists, is contract testing **inside** the pipeline.

### 11. Worked example: three checks side by side, by code

Section 5's table came from class runs and separate tests. This lesson-only script produces the whole table in one run, adds a third consumer, and tries one change from the consumer's side. Run it in your `06-deeper-validation` folder after Topic 2:

```python
# contract_matrix_extra.py - values, schema and contracts side by side, for every kind of change
import contextlib
import copy
import glob
import io
import json

from api_run import check_response, send_all
from mock_api import start_mock

with contextlib.redirect_stdout(io.StringIO()):    # verify_contracts.py runs when imported: hide it
    from verify_contracts import check_interaction


class Reply:
    """A response whose body may have been changed in memory (status_code and json(), like requests)."""
    def __init__(self, status_code, body):
        self.status_code, self.body = status_code, body

    def json(self):
        return self.body


def rename_total(body):
    return {("grand_total" if k == "total" else k): v for k, v in body.items()}


def add_currency(body):
    return dict(body, currency="USD")


# name, mock bug mode, change made in memory to every successful response
CHANGES = [("no change", None, None), ("no_discount", "no_discount", None),
           ("second_coupon_allowed", "second_coupon_allowed", None),
           ("missing_coupon", "missing_coupon", None), ("total_as_number", "total_as_number", None),
           ("total renamed grand_total", None, rename_total), ("currency added", None, add_currency)]

with open("designs/US-205-v2-api-plan.json", encoding="utf-8") as f:
    PLANS = json.load(f)
CONTRACTS = []
for path in sorted(glob.glob("contracts/*.json")):
    with open(path, encoding="utf-8") as f:
        CONTRACTS.append(json.load(f))
CONTRACTS.append({"consumer": "order-history", "interactions": [   # in memory only (Your Turn 2)
    {"description": "read a $60.00 cart",
     "requests": [{"method": "POST", "path": "/carts", "body": {"subtotal": "60.00"}},
                  {"method": "GET", "path": "/carts/{cart_id}"}],
     "status": 200, "fields": {"subtotal": "string", "total": "string"}}]})


def respond(base_url, steps, change):
    response = send_all(base_url, steps)
    body = response.json()
    if change and response.status_code < 400:
        body = change(body)
    return Reply(response.status_code, body)


print("change                      values  schema  " + "  ".join(c["consumer"] for c in CONTRACTS))
for name, mode, change in CHANGES:
    base_url, server = start_mock(mode)
    problems = []
    for plan in PLANS:
        problems += check_response(plan["expect"], respond(base_url, plan["requests"], change))
    values = "FAIL" if any(p.startswith(("RS1", "RS2")) for p in problems) else "pass"
    schema = "FAIL" if any(p.startswith("RS3") for p in problems) else "pass"
    kept = []
    for contract in CONTRACTS:
        broken = any(check_interaction(i, respond(base_url, i["requests"], change))
                     for i in contract["interactions"])
        kept.append(f"{'BROKEN' if broken else 'KEPT':{len(contract['consumer'])}}")
    server.shutdown()
    print((f"{name:27} {values:7} {schema:7} " + "  ".join(kept)).rstrip())

# The receipt team starts reading a field the API doesn't send yet, and updates its contract first
receipt = copy.deepcopy(next(c for c in CONTRACTS if c["consumer"] == "email-receipt"))
receipt["interactions"][0]["fields"]["discount"] = "string"
base_url, server = start_mock()
problems = check_interaction(receipt["interactions"][0], respond(base_url, receipt["interactions"][0]["requests"], None))
server.shutdown()
print(f"email-receipt with a new 'discount' field: {'; '.join(problems) or 'KEPT'}")
```

**What this code does:**

- It imports `check_response` and `send_all` from your `api_run.py`, and `check_interaction` from your `verify_contracts.py`. That file has no `if __name__ == "__main__":` guard, so importing it runs every contract once; `redirect_stdout` hides its two lines.
- **`CHANGES`** lists seven changes. Five are the mock's own bug modes. Two are made **in memory**: `rename_total` and `add_currency` change the body of every successful response after it arrives, so `mock_api.py` stays as it is.
- **`Reply`** is a small stand-in for a `requests` response: it has `status_code` and `json()`, the only two things `check_response` and `check_interaction` use.
- **`CONTRACTS`** holds the two contract files plus `order-history`, a third consumer defined only in this script (the handout's Your Turn 2): it reads a cart with `GET /carts/{cart_id}` and uses `subtotal` and `total`.
- For each change it reports **values** (any RS1/RS2 problem in the saved plan), **schema** (any RS3 problem) and every consumer's contract.

`python contract_matrix_extra.py` printed:

```text
change                      values  schema  checkout-ui  email-receipt  order-history
no change                   pass    pass    KEPT         KEPT           KEPT
no_discount                 FAIL    pass    KEPT         KEPT           KEPT
second_coupon_allowed       FAIL    pass    KEPT         KEPT           KEPT
missing_coupon              pass    FAIL    KEPT         BROKEN         KEPT
total_as_number             FAIL    FAIL    BROKEN       BROKEN         BROKEN
total renamed grand_total   FAIL    FAIL    BROKEN       BROKEN         BROKEN
currency added              pass    FAIL    KEPT         KEPT           KEPT
email-receipt with a new 'discount' field: CT2: 'discount' is missing
```

(Run on the course computer, with `jsonschema` 3.2.0. The table only shows pass and FAIL, so it doesn't depend on how the library words its messages.)

### 12. Reading the matrix

The first five data rows and the "currency added" row match Section 5's table exactly, now from one run. Read it by column, then by row.

**By column.** Values catch the two rule bugs and anything that changes `total`; they miss `missing_coupon` and `currency`. The schema catches every change of shape, including the harmless `currency`. Each contract breaks only for changes to fields its consumer reads. No column is redundant: remove any one, and some row loses its only FAIL or BROKEN.

**By row.** Each row is a question a team would ask before a release:

- *"We forgot to send `coupon`"* (`missing_coupon`): one consumer is hurt, the receipt. Tell that team; checkout is fine.
- *"We're sending the total as a number"* (`total_as_number`): everyone is hurt. Don't ship.
- *"We want to rename `total`"*: everyone is hurt if it's done in one step. Section 8's add-migrate-remove is the way.
- *"We want to add `currency`"*: no consumer is hurt; only the API team's own strict schema needs a new version (lesson 05, Section 8).

That's the value of a contract column: it turns "a test failed" into "**this team** is affected", which is the question a release decision actually needs answered.

### 13. A new consumer costs one contract

`order-history` was added with a few lines of JSON and no new code. Its column is identical to `checkout-ui`'s: both read `total` (and order-history also reads `subtotal`), and neither reads `coupon`. So `missing_coupon` keeps both, and `total_as_number` breaks both.

Adding a consumer changed **nothing** for the others, and the verification code didn't change at all. That's the point of keeping contracts as data: every new team that uses the API writes down what it reads, and from then on every provider change is checked against it automatically. In this script the contract lives in memory, so `verify_contracts.py` (which reads `contracts/*.json`) doesn't see it; in a real team it would be a file in the shared `contracts/` folder.

### 14. Changes from the consumer's side

The last line tries the opposite direction. The receipt team decides to print the discount, and adds `"discount": "string"` to its contract **before** the API sends it. The verification says `CT2: 'discount' is missing`: BROKEN, with no change to the API at all.

That's the right answer, and it's useful in a specific order:

1. The consumer team adds the field to its contract. Verification goes red: **the API team now knows exactly what's wanted**, and by whom.
2. The API team adds `discount` to the response. Verification goes green.
3. Only then does the receipt team release code that reads `discount`.

If the receipt shipped at step 1, its emails would break for real. So a red contract is also a signal **to the consumer**: don't release yet. Tools such as Pact call this check "can I deploy?": a consumer may only release when the provider version it will meet keeps its contract.

### 15. How the in-memory changes work

`rename_total` and `add_currency` take a real body from the mock and return a changed copy. Why not edit `mock_api.py` instead?

- **The starter file stays as it is**, so every other checkpoint in the folder still matches.
- **The change is precise.** It touches only successful responses (`status < 400`), exactly as a real rename or new field would, and the errors stay untouched.
- **It's the same idea as Monday's stand-in for `call_ai`**: change what a function returns, not the code behind it, so the experiment can't leak into anything else.

The limit is honest: an in-memory change shows what checks **would** report for a body like this. It doesn't prove the real API would produce that body. For a real API change, the API team runs the same contracts against their real build.

### 16. From a report to a gate

Everything so far **reports** a broken contract. Nothing yet **stops** anything. Run `verify_contracts.py` with `MOCK_BUG=missing_coupon` on the course computer and ask the shell for its exit code (`echo $?` in Git Bash, `$LASTEXITCODE` in PowerShell):

```text
checkout-ui | KEPT | -
email-receipt | BROKEN | apply SAVE10 to a $60.00 cart: CT2: 'coupon' is missing
exit code: 0
```

Exit code 0 means "success" to every pipeline. So a pipeline running this file would print a BROKEN line and carry on to release. On Thursday, Lecture 07 explains why the exit code is the only signal a pipeline understands, and its Your Turn 2 adds a `contract-tests` job with exactly this fix: one line at the end that exits 1 when any contract is BROKEN.

The general point applies to every check this week: **a check only protects you once a failure changes the exit code.** Until then it's a report, useful for people but invisible to the pipeline.

### 17. Common mistakes and how to spot them

- **Contracts that check values.** Symptom: contracts break whenever a business rule changes. Fix: fields and types only.
- **Provider-written contracts.** Symptom: contracts list everything the API sends. Fix: each consumer lists what it reads.
- **A strict schema used as a contract.** Symptom: harmless additions block releases. Fix: schemas describe; contracts decide.
- **Breaking changes in one step.** Symptom: an outage for every consumer. Fix: add, migrate, remove.
- **Contracts nobody runs.** Symptom: a broken consumer found by a customer. Fix: run every contract on every provider change.
- **Releasing a consumer before its contract is kept.** Symptom: emails missing a field the code expects. Fix: a red contract means the consumer waits too.
- **Editing the provider to try a change.** Symptom: a starter file left modified, and other checks stop matching. Fix: change responses in memory for experiments.

## Practice Exercises

All exercises use your `06-deeper-validation` folder after Topic 2. Turn bug modes off afterwards (`Remove-Item Env:MOCK_BUG`). Back up any file you change and restore it afterwards.

**Exercise 1: Predict per consumer (easy, ✍️).** From the two contracts, predict KEPT or BROKEN for each consumer under `no_discount`, `second_coupon_allowed`, `missing_coupon` and `total_as_number`. Then run `python verify_contracts.py` with each and compare.

**Exercise 2: Read a contract (easy, ✍️).** In `contracts/checkout-ui.json`, which interaction would break if the API started sending error messages under the key `message` instead of `error`? Which consumer wouldn't notice?

**Exercise 3: A consumer asks for more (medium).** In `contracts/email-receipt.json`, add `"discount": "string"` to the interaction's `fields`. Run `python verify_contracts.py`. Who must act now, and what are the two possible outcomes of their conversation? Restore the file.

**Exercise 4: A rename (medium).** Back up `mock_api.py`. In the `show` function, just before `return body`, add `body["grand_total"] = body.pop("total")`. Run `python verify_contracts.py` and `python api_run.py`. Which consumers break? Then write the three steps of Section 8 for this change. Restore the backup.

**Exercise 5: An agent drafts a contract (medium, 🤖 Claude).** Give Claude this consumer code and ask it to write a contract in the format of `contracts/email-receipt.json`:

```python
def order_summary(cart):
    line = f"Subtotal ${cart['subtotal']}, total ${cart['total']}"
    if cart.get("coupon"):
        line += f" (coupon {cart['coupon']})"
    return line
```

Review its draft: did it list `coupon` as a string, although it may be `null`? Did it add fields the code never reads?

**Exercise 6: Another in-memory change (easy).** Add a change to `CHANGES` that turns every `subtotal` into a number. Predict the values, schema and three contract cells before running. Which consumers break?

**Exercise 7: Order history, more fields (medium).** Make the in-memory `order-history` contract also read `coupon` as a string. Run it. Which row changes, and why does "no change" now break it too? (Hint: what is `coupon` in a new cart?)

**Exercise 8: A contract for a refused coupon (medium).** Add an interaction to the in-memory `order-history` contract: apply BOGUS, expect 400 and an `error` string. Which changes in `CHANGES` break it? Why can't the two in-memory changes break it?

**Exercise 9: Plan a rename (harder, ✍️).** Using the matrix, write the three-step plan to rename `total` to `grand_total`: what each step changes, which matrix row each step looks like, and which team acts at each step.

## Knowledge Check

1. What's the difference between a provider and a consumer?
2. What does a consumer contract list, and who writes it?
3. What do CT1 and CT2 check, and what don't they check?
4. Why did `missing_coupon` break one contract and not the other?
5. Why was adding `currency` fine for the contracts but not for the schema?
6. How do you rename a field without breaking any consumer?
7. Which column alone shows which team is affected by a change?
8. Why does the schema column fail for "currency added" while every contract is KEPT? Who is right?
9. The receipt adds `discount` to its contract before the API sends it. What happens, and why is that useful?
10. Why are the rename and the new field made in memory instead of in `mock_api.py`?
11. What does adding the `order-history` contract change for the other consumers?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. The provider is the API; a consumer is a program that calls it.
2. The requests it sends and the status and fields (with types) it reads; the consumer's team writes it.
3. CT1: the status. CT2: each field the consumer reads is present with the right type. Not business values.
4. Only the receipt email reads `coupon`; the checkout page's contract doesn't mention it.
5. Contracts list only the fields a consumer reads; the strict schema rejects any extra field.
6. Add the new field alongside the old one, let every consumer migrate and update its contract, then remove the old field.
7. The contract columns: one per consumer, each BROKEN only for changes to fields that consumer reads.
8. The strict schema describes exactly what the API sends, so a new field fails it; no consumer reads `currency`, so no contract breaks. Both are right: the API team updates and versions its schema, and no consumer has to change.
9. Its contract is BROKEN (`'discount' is missing`) until the API adds the field. That tells the API team exactly what's wanted, and tells the receipt team not to release yet.
10. So the starter file stays unchanged and the experiment can't leak into other checks; it only shows what the checks would report for such a body.
11. Nothing: their results are the same and the verification code doesn't change. A new consumer only adds its own column.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Provider** | The API being used, here the Coupon API |
| **Consumer** | A program or team that uses an API, e.g. the checkout page |
| **Contract** | What one consumer relies on: requests, statuses and fields |
| **Interaction** | One request sequence in a contract, with its expected status and fields |
| **KEPT / BROKEN** | Whether the provider still gives a consumer everything in its contract |
| **Add, migrate, remove** | Changing a field in three safe steps |
| **Pact** | A popular contract-testing tool; its **broker** shares contracts between teams |
| **Matrix (of checks)** | One row per change, one column per kind of check or consumer |
| **"Can I deploy?"** | A consumer releases only when the provider it will meet keeps its contract |
| **In-memory change** | A change made to a response after it arrives, so the provider's code stays untouched |

## Summary

- Contract testing closes the gap between a **provider** and its **consumers**.
- Each **consumer writes down** what it reads; `verify_contracts.py` reports **KEPT or BROKEN per consumer**.
- Contracts are **loose on purpose**: fields and types, not values, and extra fields are fine.
- **Values, schemas and contracts** each catch something the others don't.
- Breaking changes go **add, migrate, remove**, so no consumer breaks.
- One run of the **matrix** shows rule bugs (values), shape changes (schema) and **who is affected** (contracts).
- A consumer can change its contract **first**; the red result tells the provider what's wanted and the consumer to wait.

## Additional Resources

- [Martin Fowler: Contract Test](https://martinfowler.com/bliki/ContractTest.html): why contract tests sit between unit and end-to-end tests.
- [Pact documentation: Introduction](https://docs.pact.io/): consumer-driven contracts and the broker.
