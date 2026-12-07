# Schema Validation

> **Goes with:** Lecture 06 (*Deeper Validation*), Topic 1, handout `06-deeper-validation.md`. **Folder:** `week09/06-deeper-validation/`. **Files:** `api_run.py` (extended in the lecture); `schemas/cart.json`, `schemas/error.json`, `mock_api.py` (starter); `schema_cases_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Tell** a value check from a shape check, and say what each one misses.
- **Read** `schemas/cart.json` and name the keyword that rejects a given body.
- **Explain** how `schema_problems` chooses a schema and reports every mismatch.
- **Decide** how strict a schema should be, and whose schema it is.
- **Explain** why a schema generated from real responses can't be trusted as it is.

## Why This Matters

Lecture 05's checks only looked at what each test case cared about: a total, an error. Everything else in the response was ignored. So when the API starts sending carts **without** their `coupon` field, every test still passes. The checkout page doesn't mind. The receipt email, which prints "Coupon used: SAVE10", now prints nothing, and nobody finds out until a customer asks.

The fix isn't another value check for every field in every test. It's a single description of what a correct response **looks like**, checked against every response automatically. That description is a **JSON Schema**, and you already know how to read one from Week 8.

## The Concept

### 1. Values versus shape

| Question | Kind | Rule |
|---|---|---|
| Is the total `"45.00"`? | Value: is it the **right** answer? | RS2 |
| Is this a proper cart: `cart_id`, `subtotal`, `total`, `coupon`, all the right types? | Shape: is it a **well-formed** answer? | RS3 |

You need both. A value check sees a wrong total but not a missing field nobody asked about. A shape check sees the missing field but accepts `"total": "99.00"` on a $50.00 cart, because 99.00 is perfectly well-formed money.

**Analogy: checking a passport at a border.** One check is "does this document have every page, a photo, a number in the right format?" (shape). Another is "is this the person in the photo?" (value). A forged passport can pass the first; a real passport for the wrong person passes it too.

### 2. The cart schema

`schemas/cart.json` describes every 2xx response:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "Cart",
  "type": "object",
  "required": ["cart_id", "subtotal", "total", "coupon"],
  "properties": {
    "cart_id": {"type": "string"},
    "subtotal": {"type": "string", "pattern": "^[0-9]+\\.[0-9]{2}$"},
    "total": {"type": "string", "pattern": "^[0-9]+\\.[0-9]{2}$"},
    "coupon": {"type": ["string", "null"]}
  },
  "additionalProperties": false
}
```

Read it keyword by keyword:

- **`required`**: these four fields must be there.
- **`type`**: `total` must be a string. `coupon` may be a string **or** `null` (a new cart has no coupon yet).
- **`pattern`**: a regular expression for money: digits, a dot, exactly two digits. `"45.00"` matches; `"45.0"` and `"-5.00"` don't.
- **`additionalProperties: false`**: no fields other than these four.

`schemas/error.json` is smaller: one required field, `error`, a string with `minLength: 1`, and nothing else.

### 3. The check: `schema_problems`

```python
def schema_problems(body, status):
    """RS3: the body has the shape the spec promises: a cart for 2xx, an error for 4xx."""
    schema = CART_SCHEMA if status < 400 else ERROR_SCHEMA
    return [f"RS3: {error.message}" for error in Draft7Validator(schema).iter_errors(body)]
```

- **Two schemas, chosen by status.** A 2xx answer is a cart; a 4xx answer is an error. Using the cart schema on an error would report RS3 on every rejection.
- **`Draft7Validator(schema)`** builds a checker for one schema (draft 7, the version our files declare).
- **`iter_errors(body)`** gives **every** mismatch, not just the first, so one line shows everything wrong.
- **`error.message`** is the library's own explanation, such as `'coupon' is a required property`.

`check_response` adds these to RS1 and RS2 with `problems += schema_problems(body, response.status_code)`, so every response is checked for shape, whatever the test case.

### 4. What the schema catches

In class, two new bug modes showed the difference:

```text
MOCK_BUG=missing_coupon
TC-205-01 | FAIL | RS3: 'coupon' is a required property
TC-205-05 | FAIL | RS3: 'coupon' is a required property

MOCK_BUG=total_as_number
TC-205-01 | FAIL | RS2: total is 45.0, expected '45.00'; RS3: 45.0 is not of type 'string'
```

`missing_coupon` **survived** all of Lecture 05's checks; only RS3 kills it. With `total_as_number`, RS2 also fails, but RS3 says **why**: the type is wrong. Why do TC-205-02, 03 and 04 pass with `missing_coupon`? Their last responses are **errors**, checked against the error schema, which has no `coupon` at all.

### 5. Reading the messages

`jsonschema` messages follow a few patterns. Each points at one keyword:

| Message | Keyword | Meaning |
|---|---|---|
| `'coupon' is a required property` | `required` | A field is missing |
| `45.0 is not of type 'string'` | `type` | Right field, wrong type |
| `'45.0' does not match '^[0-9]+\\.[0-9]{2}$'` | `pattern` | Right type, wrong format |
| `Additional properties are not allowed ('currency' was unexpected)` | `additionalProperties` | An extra field |
| `'' should be non-empty` | `minLength` | An empty error message |

### 6. What the schema can't catch

With `no_discount`, every response has a perfect shape. Only RS2 notices the total is wrong. Week 8 said it plainly: **a schema checks shape, not meaning**. That's why RS3 is added **to** RS1 and RS2, never instead of them. A pattern gets close to values, but only their format: `"45.0"` fails it; `"91.00"` on a $100.00 cart passes.

### 7. How strict should a schema be?

`additionalProperties: false` is the strictest choice. In a test, adding a harmless `"currency": "USD"` to every cart in a copy of the mock made the discount tests fail:

```text
TC-205-01 | FAIL | RS3: Additional properties are not allowed ('currency' was unexpected)
```

Yet adding a field is the **safe** kind of change (Monday's lesson 03): programs that don't know a field ignore it. So who's right? It depends on **whose** schema it is:

- **The API team's own description** of what they send: strict is useful. It forces them to update the schema, and its version, when the response changes.
- **A consumer's needs**: strict is harmful. The checkout page doesn't care about `currency`; failing its tests would block a harmless change.

Rule of thumb: **use a strict schema to describe what the API sends; don't use it to decide what consumers need.** That second job is contract testing, in lesson 06.

### 8. When the API changes: version the schema

If `currency` is added for real in version 1.1 of the API, the API team adds it to the schema and calls it "Cart (Coupon API 1.1)". The old schema is **kept**, not edited, so old responses can still be checked against the version that produced them. It's the same rule you used for agent instructions in Week 8: never edit v1, make v1.1.

**An illustrative scenario** (invented for this course): a team changed their database layer, and prices that used to be sent as `"19.99"` were now sent as `19.99`. The API team's own tests compared loosely and passed. The website displayed prices fine. The mobile app, which formatted prices from strings, crashed for every user who updated that week. One `"type": "string"` in a schema, checked on every response, would have caught it before release.

### 9. Schemas for what you send, too

The same tool can check a plan's **request bodies** before they go. A schema for the coupon body could require exactly one field, `code`, a non-empty string. A plan that sends `{"code": 10}` or `{"coupon": "SAVE10"}` would be stopped before any request is sent. Should a test ever send an invalid body? Yes, on purpose, in a negative test case that says so. The difference is intent.

### 10. Where schemas come from

In real projects you rarely write an API's schema yourself. It usually comes from an **OpenAPI specification** published by the API team, or is generated from their code. When nothing exists, you can draft one from example responses, and an AI is good at that. But then **review it as a requirement**: a schema drafted from examples describes what the API **happened** to send, bugs included. If the examples had `total` as a number, so will the schema. Like test expectations, a schema needs a source other than the system under test.

### 11. Worked example: one body for each kind of message

Section 5's table listed the messages `jsonschema` gives. This lesson-only script produces each of them from a body written by hand, plus a few bodies that **pass**, and then checks request bodies with a schema of their own. Run it in your `06-deeper-validation` folder after Topic 1:

```python
# schema_cases_extra.py - one body for each kind of schema message, and a schema for what we send
from jsonschema import Draft7Validator

from api_run import CART_SCHEMA, schema_problems

GOOD = {"cart_id": "c1", "subtotal": "50.00", "total": "45.00", "coupon": "SAVE10"}
BODIES = [
    (200, "a correct cart", GOOD),
    (200, "coupon missing", {k: v for k, v in GOOD.items() if k != "coupon"}),
    (200, "total as a number", dict(GOOD, total=45.0)),
    (200, "total with one decimal", dict(GOOD, total="45.0")),
    (200, "a negative total", dict(GOOD, total="-5.00")),
    (200, "an extra field", dict(GOOD, currency="USD")),
    (201, "a new cart (coupon null)", dict(GOOD, total="50.00", coupon=None)),
    (200, "two problems at once", {"cart_id": "c1", "subtotal": 50, "total": "45.00"}),
    (400, "an empty error message", {"error": ""}),
    (400, "an error with a code", {"error": "Coupon code not recognised", "code": "E42"}),
    (200, "a wrong total, well formed", dict(GOOD, total="99.00")),
]
print("1. schema_problems on hand-made bodies")
for status, name, body in BODIES:
    print(f"   {status} {name}: {'; '.join(schema_problems(body, status)) or 'no problems'}")

# 2. A schema for the coupon request body, checked before anything is sent
COUPON_REQUEST = {"type": "object", "required": ["code"],
                  "properties": {"code": {"type": "string", "minLength": 1}},
                  "additionalProperties": False}
print("2. Coupon request bodies")
for body in [{"code": "SAVE10"}, {"code": 10}, {"coupon": "SAVE10"}, {}, {"code": ""}]:
    problems = [e.message for e in Draft7Validator(COUPON_REQUEST).iter_errors(body)]
    print(f"   {body}: {'; '.join(problems) or 'no problems'}")

print(f"3. The cart schema's required fields: {CART_SCHEMA['required']}")

# 4. For code, use the keyword and the field, not the message
body = {"cart_id": "c1", "subtotal": 50, "total": "45.00"}
print("4. Two problems at once, as code sees them")
for error in Draft7Validator(CART_SCHEMA).iter_errors(body):
    print(f"   validator={error.validator!r} path={list(error.path)}")
```

**What this code does:**

- It imports `schema_problems` and `CART_SCHEMA` from your `api_run.py`. Topic 1 put `api_run.py`'s run code inside `if __name__ == "__main__":`, so this import runs nothing.
- `BODIES` lists a status, a name and a body. Each body changes **one** thing in a correct cart (except "two problems at once"), so each message has one cause.
- Part 2 defines `COUPON_REQUEST`, a schema for the body of `POST /carts/{cart_id}/coupon`, and checks five bodies with `Draft7Validator` directly.

Run in the cloud workspace for this lesson (Python with `jsonschema` 4.26.0), `python schema_cases_extra.py` printed:

```text
1. schema_problems on hand-made bodies
   200 a correct cart: no problems
   200 coupon missing: RS3: 'coupon' is a required property
   200 total as a number: RS3: 45.0 is not of type 'string'
   200 total with one decimal: RS3: '45.0' does not match '^[0-9]+\\.[0-9]{2}$'
   200 a negative total: RS3: '-5.00' does not match '^[0-9]+\\.[0-9]{2}$'
   200 an extra field: RS3: Additional properties are not allowed ('currency' was unexpected)
   201 a new cart (coupon null): no problems
   200 two problems at once: RS3: 'coupon' is a required property; RS3: 50 is not of type 'string'
   400 an empty error message: RS3: '' should be non-empty
   400 an error with a code: RS3: Additional properties are not allowed ('code' was unexpected)
   200 a wrong total, well formed: no problems
2. Coupon request bodies
   {'code': 'SAVE10'}: no problems
   {'code': 10}: 10 is not of type 'string'
   {'coupon': 'SAVE10'}: 'code' is a required property; Additional properties are not allowed ('coupon' was unexpected)
   {}: 'code' is a required property
   {'code': ''}: '' should be non-empty
3. The cart schema's required fields: ['cart_id', 'subtotal', 'total', 'coupon']
4. Two problems at once, as code sees them
   validator='required' path=[]
   validator='type' path=['subtotal']
```

### 12. Reading part 1: every keyword, and two passes worth noticing

Each failing body points at exactly one keyword of `schemas/cart.json` or `schemas/error.json`:

| Body | Keyword | Message starts |
|---|---|---|
| coupon missing | `required` | `'coupon' is a required property` |
| total as a number | `type` | `45.0 is not of type 'string'` |
| total with one decimal, a negative total | `pattern` | `... does not match '^[0-9]+\.[0-9]{2}$'` |
| an extra field (cart), an error with a code | `additionalProperties` | `Additional properties are not allowed (...)` |
| an empty error message | `minLength` | `'' should be non-empty` |

"Two problems at once" reports **both**: the missing coupon and the number subtotal. That's `iter_errors` at work (Section 3). With a check that stopped at the first problem, you'd fix the coupon, run again, and only then learn about the subtotal.

Two bodies **pass**, and both are worth noticing:

- **A new cart with `"coupon": null`** passes because the schema allows `["string", "null"]`. Without that, every `201 Created` would fail RS3, because a new cart has no coupon yet. A schema has to describe **every** valid state, not just the most common one.
- **A wrong total, well formed** (`"99.00"` on a cart that should say `"45.00"`) passes, as Section 6 said: shape, not meaning.

The **negative total** is a design question hiding in a regular expression. `^[0-9]+\.[0-9]{2}$` allows no minus sign, so a negative total is rejected. That's right for this shop (a total can't go below zero), but it's a decision, and it's written only in the pattern. The same pattern also rejects `1,000.00` and accepts `0050.00`. A pattern encodes several decisions at once; read it as carefully as code.

### 13. Messages change between library versions

The same script was also run on the course's own computer, which has an older `jsonschema` (3.2.0). Every line was the same except two: the empty error message and the empty code were reported as `'' is too short` instead of `'' should be non-empty`. Same check, same keyword (`minLength`), different words.

That has a practical consequence. **Don't write tests that compare a library's messages word for word.** A library update would break them though nothing in your API changed. When code needs to react to a schema problem, use the keyword instead: every error from `iter_errors` has a `validator` attribute (`"required"`, `"type"`, `"pattern"`, `"minLength"`, ...) and a `path` saying which field. Part 4 of the script shows them for "two problems at once": `validator='required'` with an empty path (the problem is the cart itself, which lacks a field) and `validator='type'` with the path `['subtotal']`. Both versions used for this lesson give exactly these names. The messages are for people reading a report; the keyword and path are for code.

It's the same lesson as Tuesday's step vocabulary and Monday's rule IDs: give code a stable name to work with, and keep the friendly words for people.

### 14. Reading part 2: checking what you send

`COUPON_REQUEST` describes the coupon body: exactly one field, `code`, a non-empty string. It rejects:

- `{"code": 10}`: a number, so `10 is not of type 'string'`;
- `{"coupon": "SAVE10"}`: the wrong field name, reported twice (no `code`, and an unexpected `coupon`);
- `{}`: no `code` at all, the case lesson 03's RQ6 catches;
- `{"code": ""}`: an empty code.

Where would this run? In the plan gate, **before** anything is sent: for every request in a plan, look up the schema for its endpoint and check its body. That's RQ6 generalised: instead of one hand-written rule per field, one schema per endpoint. It catches the same "plan mistake that looks like an API bug" as RQ6, for every field at once.

A request schema also helps the agent. Put it in the planner's instructions next to the specification, and the planner sees exactly what each body must contain. As always, telling the agent and checking it in code go together.

### 15. Response schemas and request schemas side by side

| | Response schema (RS3) | Request schema |
|---|---|---|
| Checks | What the API sends back | What the plan will send |
| When | After each response | Before anything is sent |
| A failure means | The API (or the mock) broke its promise | The plan is wrong: back to the planner |
| Strictness | Strict when it's the API's own description (Section 7) | Strict: a request with an unexpected field is a planning mistake |
| Who keeps it | The API team, versioned with the API | The same team, in the same spec |

Both come from the same place: the specification. That's why real projects keep them in one OpenAPI file (Section 10). The request and response schemas of an endpoint then change together, under one version number.

### 16. Common mistakes and how to spot them

- **Schema instead of value checks.** Symptom: `no_discount` passes. Fix: RS3 **and** RS2.
- **One schema for every response.** Symptom: RS3 on every 4xx. Fix: choose by status.
- **Stopping at the first error.** Symptom: fixing one problem only to find the next. Fix: `iter_errors`.
- **Editing the old schema.** Symptom: old saved responses suddenly "fail". Fix: a new version.
- **Trusting a generated schema.** Symptom: the schema allows the bug. Fix: review it against the specification.
- **Testing a library's message text.** Symptom: tests break after a library update. Fix: use the error's `validator` and `path`.
- **A schema that forgets a valid state.** Symptom: RS3 on every new cart. Fix: allow `null` where the spec does.

## Practice Exercises

All exercises use your `06-deeper-validation` folder after Topic 1. Turn bug modes off afterwards (`Remove-Item Env:MOCK_BUG`). Don't change the ready-made schemas: copy them for experiments.

**Exercise 1: Which keyword? (easy, ✍️).** For each cart body, name the keyword in `schemas/cart.json` that rejects it, or say it's valid: (a) `"total": "45.0"`; (b) `"total": 45`; (c) no `coupon` field; (d) `"coupon": null`; (e) an extra `"note": "thanks"`; (f) `"subtotal": "-5.00"`.

**Exercise 2: Check by hand in Python (easy).** In a Python shell inside the folder, load `schemas/error.json` with `json.load`, make a `Draft7Validator`, and print every message for `{"error": ""}` and for `{"message": "Cart not found"}`. Did you predict both messages for the second one?

**Exercise 3: The full table (medium).** Run `python api_run.py` with no bug and with each of the four bug modes. Make a table: one row per mode, one column each for RS1, RS2 and RS3, marking which fired. Which modes does only one rule catch, and which rule is it each time?

**Exercise 4: A request schema (medium).** Write `schemas/coupon-request.json`: an object with exactly one required field, `code`, a non-empty string. In a Python shell, check every coupon request body in `designs/US-205-v2-api-plan.json` against it. Then try `{"code": 10}`.

**Exercise 5: A schema from examples (medium, 🤖 Claude).** Run `python try_mock.py` and copy its three responses. Ask Claude: *"Write a JSON Schema (draft 7) for these Coupon API cart responses."* Compare it with `schemas/cart.json`. Did it allow `coupon` to be `null`? Did it add a money pattern? Would it accept `"total": 45`? Which differences matter?

**Exercise 6: Find the keyword (easy).** Change part 4 to check the "an extra field" and "total with one decimal" bodies instead. Predict each `validator` and `path` before running. Why is the path empty for one of them?

**Exercise 7: A pattern decision (medium, ✍️).** Write down every decision `^[0-9]+\.[0-9]{2}$` makes about money (negative values, thousands separators, leading zeros, a maximum). Which of them does `api_spec.md` actually state? Which are questions for the API team?

**Exercise 8: Request schemas in the gate (medium).** In a lesson-only copy of `api_plan.py` (`api_plan_schema_extra.py`), check every coupon request's body against `COUPON_REQUEST` before the plan is saved. Run it offline and in practice mode. Does it report anything the RQ rules didn't?

**Exercise 9: A schema for a new cart (harder).** A new cart (201) always has `"coupon": null` and `total` equal to `subtotal`. Write a schema for it that requires `coupon` to be `null`. Which part of "total equals subtotal" can a schema check, and which can't it?

## Knowledge Check

1. What does a shape check catch that a value check misses, and the other way round?
2. Why are there two schemas, and how does the code choose?
3. What does `additionalProperties: false` do, and when is it harmful?
4. Why does `schema_problems` use `iter_errors`?
5. Why did TC-205-02 pass with `missing_coupon`?
6. Why can't you trust a schema generated from the API's own responses?
7. Which keyword does each of these break: a missing field, a number instead of a string, `"45.0"`, an extra field, an empty message?
8. Why does a new cart with `"coupon": null` pass the cart schema?
9. Why did the same check print `'' should be non-empty` in one place and `'' is too short` in another, and what should tests rely on instead?
10. What does a request schema check, and when should it run?
11. Why is a regular expression for money a set of decisions?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Shape: missing fields, wrong types or formats in fields no test looks at. Value: a well-formed but wrong answer, such as a wrong total.
2. A 2xx response is a cart and a 4xx response is an error; `status < 400` picks the cart schema, otherwise the error schema.
3. It rejects any field not listed. It's harmful when used for a consumer's needs, because it fails harmless additions.
4. To report every mismatch at once, not just the first.
5. Its last response is an error (400), checked against the error schema, which has no `coupon`.
6. It describes what the API happened to send, bugs included; it needs an independent source, like the specification.
7. `required`, `type`, `pattern`, `additionalProperties`, `minLength`.
8. The schema lists `coupon` as `["string", "null"]`, because a new cart has no coupon yet. A schema has to allow every valid state.
9. Different versions of `jsonschema` (4.26.0 and 3.2.0) word the `minLength` message differently. Code should rely on each error's `validator` and `path`, which stay the same.
10. That the body a plan will send has the shape the endpoint expects (for the coupon: exactly one non-empty string `code`). It runs in the plan gate, before anything is sent.
11. One pattern decides several things at once: no negative amounts, no thousands separators, leading zeros allowed, no maximum. Each is a choice someone should be able to point to in the spec.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **JSON Schema** | A machine-readable description of what valid JSON looks like |
| **Schema validation** | Checking every response against its schema (RS3) |
| **`required` / `type` / `pattern`** | Keywords for: fields that must exist / their types / their text format |
| **`additionalProperties: false`** | No fields other than the listed ones |
| **Additive change** | Adding a field: safe for programs that ignore unknown fields |
| **OpenAPI** | A standard format for API specifications, including response schemas |
| **Request schema** | A schema for the body a test sends, checked before it's sent |
| **`validator` / `path`** | The keyword an error broke and the field it's about: stable names for code to use |
| **State (of a resource)** | One of the valid forms a body can take, such as a new cart with no coupon |

## Summary

- **Schema validation (RS3)** checks the full **shape** of every response; value checks (RS2) check the **right answer**. You need both.
- `schema_problems` picks the **cart or error schema by status** and reports **every** mismatch.
- It killed `missing_coupon`, which Lecture 05's checks missed, and explained `total_as_number`.
- **Strict** schemas describe what an API sends; consumers' needs belong in **contracts**.
- **Version** schemas when the API changes, and **review** any schema generated from examples.
- Each schema message points at one **keyword**; tests should use `validator` and `path`, because the **words change between versions**.
- A **request schema** in the plan gate catches body mistakes before anything is sent.

## Additional Resources

- [Understanding JSON Schema](https://json-schema.org/understanding-json-schema/): `required`, `type`, `pattern` and `additionalProperties`.
- [jsonschema (Python) documentation](https://python-jsonschema.readthedocs.io/en/stable/): `Draft7Validator` and `iter_errors`.
