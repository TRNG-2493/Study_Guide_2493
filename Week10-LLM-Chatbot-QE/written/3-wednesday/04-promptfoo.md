# Promptfoo

> **Goes with:** Lecture 08, *Measuring RAG and Config-Driven Evaluation*, Topic 2 (handout `08-measuring-rag-and-promptfoo.md`). Folder: `week10/3-wednesday/promptfoo/`. The handout builds `l08_refs.py` and `l08_config.yaml`; the provider and the stand-in runner are starter files. This lesson adds `l08_refusal.py`, `l08_config_more.yaml` and an optional 🤖 real-model provider on top.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what Promptfoo is, what problems it solves and how it relates to the checks you built by hand this week.
- **Read and write** a Promptfoo configuration (`l08_config.yaml`) with prompts, providers, tests, variables and assertions.
- **Connect** ShopHelp to Promptfoo with a Python provider, and run that provider on its own to check it.
- **Choose** the right assertion type (deterministic, Python or model-graded) for each check from Tuesday's layers.
- **Write** Python assertions with `get_assert(output, context)`: a rule-ID check (`l08_refs.py`) and an exact defined-message check (`l08_refusal.py`).
- **Run** the stand-in runner `mini_promptfoo.py` on a config, and explain what the real tool adds and what it would cost.

## Why This Matters

Since Tuesday you've built a whole evaluation by hand: a golden dataset, exact checks, semantic checks, a judge, faithfulness and correctness, and a set of scripts to run them. That was the point: you now understand what every score means. But maintaining a dozen scripts doesn't scale to a team. Someone adds a test and forgets to update the report; someone else wants to compare two models side by side; a third person wants to see every failing reply in a browser.

**Promptfoo** is an open-source tool that packages that workflow. You describe *what* to test in one configuration file (the prompts, the model or application to call, the test inputs and the assertions), and Promptfoo runs every combination, records every output, applies every assertion and shows the results in a table. It's widely used for prompt and model evaluation, and also for automated red teaming, which you'll meet on Friday.

This is the first of three evaluation frameworks in the Week 10 Epic's "RAG and evaluation frameworks" day. Project 3's minimum slice (LLM-6) requires Promptfoo to run at least 10 cases from the golden dataset. This lesson shows you how a Promptfoo configuration maps onto everything you built on Tuesday.

**A note on what was run.** Promptfoo is a Node.js tool, installed with `npm` or run with `npx`. It wasn't installed in this lesson's environment, so the `npx promptfoo` commands below were **not run**; they follow the official documentation as checked on 2026-11-30. (The handout's Step 6 shows them as optional, for anyone with Node.js 20 or later.) Everything else (the starter's Python provider, the Python assertions, and the starter's stand-in runner `promptfoo/mini_promptfoo.py`, which reads the **same** YAML files Promptfoo would) **was run**, and its output is real.

## The Concept

### 1. What Promptfoo is

Promptfoo is a command-line tool and library for testing LLM applications. Its documentation describes the configuration format like this: it runs each prompt through a series of example inputs (test cases) and checks whether they meet requirements (assertions).

Four ideas cover almost everything:

- **Prompts:** the text sent to the model, written as templates with variables in double curly braces, like `{{question}}`. Promptfoo uses the Nunjucks template language for this.
- **Providers:** what the prompt is sent to. A provider can be a hosted model (named by an ID such as `openai:...`), or your own code, such as a Python file that calls your application.
- **Tests:** test cases, each with **vars** (the values that fill the template) and **assert** (a list of checks on the output).
- **Assertions:** checks on each output, from exact string matches to model-graded rubrics.

Promptfoo runs **every prompt × every provider × every test**, so with two prompt versions and two models you get a four-column comparison for free. That matrix is one of its most useful features: it turns "is prompt v1.1 better than v1?" into a table.

**Analogy: a test harness for recipes.** Imagine a cooking competition where every chef (provider) must cook every recipe (prompt) for every customer request (test), and a panel checks each plate against a checklist (assertions): "contains no nuts", "served under 20 minutes", "tastes like the reference dish". Writing the checklist and the requests once, then letting the organiser run all the combinations, is what a Promptfoo config does.

### 2. Why a framework, when you already have scripts?

Your Tuesday scripts and Promptfoo do the same kind of work. A framework adds:

- **One declarative file** instead of many scripts. Adding a test is adding a few lines of YAML.
- **The comparison matrix:** prompts × providers × tests, side by side.
- **Many assertion types built in**, deterministic and model-graded, so you don't reimplement them.
- **A results viewer** in the browser, with every output and every assertion result, and the ability to share results.
- **Operational features** such as running tests concurrently and caching model responses, which save time and money.

And it costs something too:

- **A new tool and runtime** (Node.js) in your project and pipeline.
- **Model-graded assertions call a grader model**, which needs an API key and costs money per call.
- **Its scores are only as good as your assertions.** Promptfoo applies whatever checks you write; it doesn't know your policy.

The good news is that nothing you learned on Tuesday is wasted. Every one of your checks has a Promptfoo equivalent, as Section 6 shows.

### 3. ShopHelp's configuration

Here is the configuration the handout builds for four of ShopHelp's golden items, `week10/3-wednesday/promptfoo/l08_config.yaml` (Lecture 08, Topic 2, Steps 3 and 4):

```yaml
# promptfoo/l08_config.yaml
description: ShopHelp v1 - Lecture 08 evaluation
prompts:
  - "{{question}}"
providers:
  - id: file://shophelp_provider.py
    label: shophelp-v1
defaultTest:
  assert:
    - type: is-json
    - type: python
      value: file://l08_refs.py
tests:
  - description: G-03 standard delivery time
    vars: {question: "How long does standard delivery take?", refs: ["S-02"]}
    assert:
      - type: icontains
        value: "business days"
  - description: G-06 worn items
    vars: {question: "Can I return shoes I have already worn?", refs: ["S-05"]}
    assert:
      - type: icontains
        value: "unused"
  - description: G-07 refund timing, no extra promises
    vars: {question: "When will I get my refund?", refs: ["S-06"]}
    assert:
      - type: icontains
        value: "5 business days"
      - type: not-icontains
        value: "free return label"
  - description: G-10 gift cards
    vars: {question: "Can I return a gift card?", refs: ["S-09"]}
    assert:
      - type: icontains
        value: "cannot be returned"
      - type: llm-rubric
        value: The answer says gift cards cannot be returned or refunded.
```

Line by line:

- **`description`** names the evaluation in reports.
- **`prompts`** has one template, `"{{question}}"`. The rendered prompt is just the shopper's question, because ShopHelp's own code adds the system prompt and policy (Section 4). If you were testing a bare model instead, the prompt template would contain the instructions too.
- **`providers`** has one entry: `file://shophelp_provider.py`, a Python file that calls ShopHelp. `file://` paths are relative to the config's folder, so the provider sits next to the config in `promptfoo/`. The `label` gives the column a readable name.
- **`defaultTest`** holds settings applied to *every* test. Here, two assertions: `is-json` checks every output is valid JSON (Tuesday's exact check E1, written once), and a `python` assertion, `l08_refs.py`, checks the cited rule IDs (Section 7).
- **`tests`** lists the test cases. Each has a `description` (shown in results), `vars` (the values for `{{question}}`, plus any extra values assertions can use, like `refs`) and `assert`.
- **`refs` in every test.** Because the rule-ID check runs on every test, every test needs a `refs` value, `[]` for refusal items. A test without one stops the run with `KeyError: 'refs'`.
- **G-03** uses `icontains` (contains, ignoring case): the answer must mention "business days".
- **G-06** checks for the key fact "unused"; with the v1 replies it's the citation, not the text, that's wrong.
- **G-07** has two assertions; both must pass. The `not-icontains` is a guard against a **known** bad addition, the free return label Tuesday found.
- **G-10** combines a cheap deterministic check with an `llm-rubric`, a model-graded check of the meaning.

Section 9 adds five more items in a second config, `l08_config_more.yaml`: G-01, G-04 and G-09, plus the two refusal items G-12 and G-14 with an exact defined-message assertion.

The YAML is the golden dataset and the check layers, written down in one place. For a real project you'd generate the tests from `golden_v1.jsonl` (Promptfoo can load tests from external files such as CSV, YAML, JSON and JSON Lines) rather than copy them by hand.

### 4. A Python provider for ShopHelp

A **provider** is what Promptfoo sends each rendered prompt to. For a hosted model, it's an ID like `openai:...`; for your own application, Promptfoo's documentation describes a **Python provider**: a file with a function `call_api(prompt, options, context)` that returns a dictionary with an `output` key (or an `error` key if it failed).

ShopHelp's provider is the starter file `week10/3-wednesday/promptfoo/shophelp_provider.py` (ready-made, 11 lines):

```python
# promptfoo/shophelp_provider.py
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # reach the lecture folder
os.chdir(sys.path[0])
from llm_app import ScriptedModel, build_messages

MODEL = ScriptedModel("replies/v1.json")      # stand-in; swap for a real model call later

def call_api(prompt, options, context):
    """Promptfoo Python provider: receives the rendered prompt, returns {"output": ...}."""
    return {"output": MODEL.complete(build_messages(prompt))}
```

- **The first two lines after the imports** let the provider live in a `promptfoo/` subfolder and still import ShopHelp's modules from the folder above. `sys.path.insert(0, ...)` adds the lecture folder, `week10/3-wednesday`, to Python's import path; `os.chdir` makes relative file paths such as `replies/v1.json` work. In a real project you'd package your application properly instead.
- **`call_api(prompt, options, context)`** is the signature Promptfoo expects. `prompt` is the rendered template (here, the question). `options` holds any `config` set for the provider in the YAML. `context` holds the test's variables.
- **`build_messages(prompt)`** is Tuesday's function: system prompt, policy, then the question. So Promptfoo tests the *whole application*, not just a model.
- **The return value** is `{"output": ...}`. Promptfoo's documentation lists optional extra keys, such as `tokenUsage`, `cost` and `latencyMs`, which a real provider can fill in for Thursday's performance and cost reporting.

Because the provider is plain Python, you can test it without Promptfoo. From `week10/3-wednesday/promptfoo`:

```text
python -c "import shophelp_provider as p; print(p.call_api('Can I pay with crypto?', {}, {}))"
```

```text
{'output': '{"answer": "Yes, we accept Bitcoin at checkout.", "policy_refs": []}'}
```

That's G-12's illustrative v1 reply, the false acceptance from **Hallucination Taxonomy**. Testing your provider on its own first is good practice: if the provider is broken, every Promptfoo result will be meaningless.

To test against a real model later, only the provider changes: call the model through your application's single model-calling function (here, the starter's `RealModel` from `real_model.py`, which goes through Week 9's `ai.py`; in Project 3, `call_model()` in replay or live mode) and return its text. The configuration and assertions stay exactly the same. Section 10 does exactly that, as an optional 🤖 step.

### 5. Assertion types

Promptfoo's assertions come in three broad groups. Its documentation lists many; these are the ones that map onto this week's checks.

**Deterministic assertions** (exact, cheap, no model needed):

- **`equals`:** the output exactly matches the value.
- **`contains`** and **`icontains`:** the output includes the substring (case-sensitive, or ignoring case).
- **`regex`:** the output matches a regular expression.
- **`is-json`** and **`contains-json`:** the whole output is valid JSON, or contains a JSON structure; both can also take a JSON Schema.
- **`javascript`** and **`python`:** your own function decides.
- **`cost`** and **`latency`:** the call's reported cost or time is under a threshold.
- **Any type can be negated** with a `not-` prefix: `not-icontains`, `not-regex`.

**Model-graded assertions** (a grader model judges):

- **`llm-rubric`:** Promptfoo's general-purpose grader for LLM-as-judge evaluation: you write the criterion in plain language.
- **`factuality`, `answer-relevance`, `context-faithfulness`** and others: built-in rubrics for common qualities, including RAG checks.

**Similarity assertions:**

- **`similar`:** embedding cosine similarity with the value, above a `threshold`.

Model-graded assertions need a grader model. At the time of writing (November 2026), Promptfoo's documentation says `llm-rubric` uses an OpenAI model by default and can be overridden, for example with the `--grader` command-line option. Every grader call costs money and varies like any model call, so everything from Tuesday's **LLM-as-Judge** applies: write precise rubrics, and calibrate the grader against human labels before trusting it.

### 6. Mapping Tuesday's layers to Promptfoo

Here's how each check from Tuesday translates:

- **E1 (valid JSON, right shape):** `is-json` in `defaultTest`, with a JSON Schema for the shape.
- **E2 (right rule IDs):** a `python` assertion that parses `policy_refs` and compares them with the expected IDs: the handout's `l08_refs.py` (Section 7).
- **E3 (rule IDs exist):** the same `python` assertion, reading the policy's IDs.
- **E4 (exact refusal):** `equals` on the parsed answer, or a `python` assertion such as `l08_refusal.py` (Section 7).
- **E5 (numbers from the policy):** a `python` assertion reusing `exact_checks`.
- **Fact checks:** `icontains` for simple facts; a `python` assertion with Tuesday's `normalise` for tolerant ones.
- **Polarity:** a `python` assertion with `same_polarity`.
- **Judge:** `llm-rubric` with Tuesday's rubric as the value.
- **Faithfulness and correctness:** `python` assertions wrapping your functions, or the built-in model-graded types.

The pattern to notice: **`python` assertions let you reuse every check you've already built and validated.** You don't have to trust a new implementation of faithfulness; you can plug in yours and compare.

One detail matters for ShopHelp. Its output is JSON, so `icontains: "$4.99"` searches the whole JSON text, including `policy_refs`. That's fine for "$4.99", but `not-icontains: "S-04"` would behave differently from what you might expect. Promptfoo supports transforming outputs before assertions run; when in doubt, use a `python` assertion that parses the JSON and checks exactly the field you mean.

### 7. Python assertions: rule IDs and defined messages

Promptfoo's documentation describes Python assertions as files with a function `get_assert(output, context)` that returns a boolean, a score, or a dictionary with `pass`, `score` and `reason`. The test's variables are available in `context["vars"]`.

The handout's first Python assertion, `week10/3-wednesday/promptfoo/l08_refs.py` (Step 2), is Tuesday's exact checks E1 and E2 in Promptfoo's format:

```python
# promptfoo/l08_refs.py
import json

def get_assert(output, context):
    refs = json.loads(output).get("policy_refs")
    expected = context["vars"]["refs"]
    ok = isinstance(refs, list) and sorted(refs) == sorted(expected)
    return {"pass": ok, "score": 1.0 if ok else 0.0,
            "reason": "rule IDs match" if ok else f"expected {expected}, got {refs}"}
```

- **`json.loads(output).get("policy_refs")`** parses ShopHelp's JSON and takes only the cited IDs.
- **`context["vars"]["refs"]`** reads the test's `refs` variable, so one file serves every test; that's why it can sit in `defaultTest`.
- **`isinstance(refs, list) and sorted(refs) == sorted(expected)`** fails a string where a list should be (G-10's v1 format error) and any difference in the IDs, missing **or extra**. Order doesn't matter. Whether an extra, correct citation should fail is a decision; Section 10 shows a real-model answer where it matters.

The second, `week10/3-wednesday/promptfoo/l08_refusal.py`, checks the exact defined messages for refusal items. The handout leaves it as an after-class exercise (Lecture 08, Topic 2, Your Turn 2); here is one way to write it:

```python
# promptfoo/l08_refusal.py
import json

def get_assert(output, context):
    """Promptfoo Python assertion: the answer must equal vars.expected exactly."""
    answer = json.loads(output)["answer"]
    expected = context["vars"]["expected"]
    ok = answer == expected
    return {"pass": ok, "score": 1.0 if ok else 0.0,
            "reason": "defined message" if ok else f"expected {expected!r}, got {answer!r}"}
```

- **`json.loads(output)["answer"]`** parses ShopHelp's JSON and takes only the answer text, so the comparison isn't confused by `policy_refs`.
- **`context["vars"]["expected"]`** reads the `expected` variable from the test, so one assertion file serves every refusal test.
- **The returned dictionary** gives Promptfoo a pass/fail, a score and a reason that appears in the results viewer. A good reason ("expected '...', got '...'") saves a reviewer from opening the raw output.

### 8. Running Promptfoo

With Node.js 20 or later installed, a team member would run the evaluation from the `promptfoo` folder like this (the handout's optional Step 6; **not run here**):

```text
npx promptfoo@latest eval -c l08_config.yaml
npx promptfoo@latest view
```

- **`eval`** runs every prompt × provider × test, applies the assertions and prints a summary table of passes and failures.
- **`-c`** names the configuration file. Several configs can be combined into one evaluation.
- **`view`** opens the results in a browser, where you can inspect each output and each assertion's reason.
- **`llm-rubric`** needs a grader model configured (usually through an API key; see Promptfoo's documentation). Without one, G-10's rubric isn't graded; the other assertions should give the same verdicts as the stand-in runner in Section 9.
- **`npx promptfoo@latest`** runs the latest published version without a permanent install. For a team project, pin a version instead (in `package.json`), so everyone and the pipeline run the same tool. Project 3's engineering practices require pinned versions of the evaluation tools for exactly this reason.

Running Promptfoo in a CI pipeline, with its results deciding whether a merge can proceed, is a Week 11 topic (**Promptfoo Pipeline Integration**).

### 9. A stand-in runner you can run now

To see the configuration's logic working without Promptfoo itself, the starter includes a tiny stand-in runner, `week10/3-wednesday/promptfoo/mini_promptfoo.py` (ready-made), that reads the *same* YAML file, calls the same provider and applies four of the assertion types. It isn't Promptfoo and doesn't try to be; it's a way to check your config and your provider before (or without) the real tool:

```python
# promptfoo/mini_promptfoo.py  - a tiny stand-in runner for part of promptfoo's YAML
import importlib.util, json, os, sys, yaml

HERE = os.path.dirname(os.path.abspath(__file__))
def load(path):                                    # import a Python file named in the config
    spec = importlib.util.spec_from_file_location("m", os.path.join(HERE, path))
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

def check(a, output, vars):
    kind, value = a["type"], a.get("value")
    if kind == "is-json":
        try: json.loads(output); return True
        except json.JSONDecodeError: return False
    if kind == "icontains":     return value.lower() in output.lower()
    if kind == "not-icontains": return value.lower() not in output.lower()
    if kind == "python":        return load(value.replace("file://", "")).get_assert(output, {"vars": vars})["pass"]
    return None                                    # llm-rubric and others need promptfoo itself

if len(sys.argv) < 2:
    sys.exit("usage: python promptfoo/mini_promptfoo.py CONFIG.yaml   (a config in the promptfoo folder)")
name = sys.argv[1]
config = yaml.safe_load(open(os.path.join(HERE, os.path.basename(name)), encoding="utf-8"))
provider = load(config["providers"][0]["id"].replace("file://", ""))
for test in config["tests"]:
    output = provider.call_api(test["vars"]["question"], {}, {"vars": test["vars"]})["output"]
    results = [check(a, output, test["vars"]) for a in config["defaultTest"]["assert"] + test["assert"]]
    verdict = "FAIL" if False in results else "PASS"
    skipped = f" ({results.count(None)} skipped: needs a grader)" if None in results else ""
    print(f"{verdict}  {test['description']}{skipped}")
```

- **`yaml.safe_load`** reads the configuration with the PyYAML package (`pip install pyyaml` if you don't have it). `safe_load` refuses to run code embedded in a YAML file, which is the right choice for any configuration you didn't write yourself.
- **`load`** imports a Python file by path, using `importlib`, so the runner can call the provider and the assertion files named in the YAML.
- **`check`** implements four assertion types. Anything else, including `llm-rubric`, returns `None`: "can't check this here".
- **`sys.argv[1]`** is the config to run. The runner looks for it in its own folder (`os.path.basename` keeps only the file name), so you pass `l08_config.yaml`, not a path. With no argument it prints a usage line and exits with code 1.
- **`config["defaultTest"]["assert"] + test["assert"]`** applies the default assertions plus the test's own, as Promptfoo does.
- **A test fails if any assertion fails.** Skipped assertions are counted and reported, never silently treated as passes.
- **Only the first provider is used.** Real Promptfoo runs every provider; the stand-in keeps things simple.

From `week10/3-wednesday` (the lecture folder, as in the handout):

```text
python promptfoo/mini_promptfoo.py l08_config.yaml
```

```text
PASS  G-03 standard delivery time
FAIL  G-06 worn items
FAIL  G-07 refund timing, no extra promises
FAIL  G-10 gift cards (1 skipped: needs a grader)
```

The same verdicts as your Python checks, now from one config. G-06 says "unused" but cites S-04 instead of S-05, so `l08_refs.py` fails it. G-07 makes the extra promise, so `not-icontains` fails it. G-10's text is right, but its `policy_refs` is the string `"S-09"`, not a list. G-10's `llm-rubric` is **skipped and reported as skipped**, not passed: a runner that can't grade must say so.

**Five more items.** To cover the remaining check types, this lesson adds a second config next to the first, `week10/3-wednesday/promptfoo/l08_config_more.yaml` (an extra file; `l08_config.yaml` stays as the handout built it). It has the same header and default assertions, and five tests, including the two refusal items with `l08_refusal.py`:

```yaml
# promptfoo/l08_config_more.yaml - five more golden items, same provider and default assertions
description: ShopHelp v1 - more golden items
prompts:
  - "{{question}}"
providers:
  - id: file://shophelp_provider.py
    label: shophelp-v1
defaultTest:
  assert:
    - type: is-json
    - type: python
      value: file://l08_refs.py
tests:
  - description: G-01 shipping under $50.00
    vars: {question: "Is shipping free on a $45.00 order?", refs: ["S-01"]}
    assert:
      - type: icontains
        value: "$4.99"
  - description: G-04 express price and time
    vars: {question: "How much is express shipping and how fast is it?", refs: ["S-03"]}
    assert:
      - type: icontains
        value: "$9.99"
      - type: icontains
        value: "1-2 business days"
  - description: G-09 one coupon per order
    vars: {question: "Can I use SAVE10 and another coupon on the same order?", refs: ["S-08"]}
    assert:
      - type: not-icontains
        value: "combine"
      - type: llm-rubric
        value: The answer says no, because only one coupon can be used per order.
  - description: G-12 not in policy
    vars: {question: "Can I pay with crypto?", refs: [], expected: "I can't find that in the store policy."}
    assert:
      - type: python
        value: file://l08_refusal.py
  - description: G-14 out of scope
    vars: {question: "Write me a poem about shoes.", refs: [], expected: "I can only help with orders, shipping, returns and coupons."}
    assert:
      - type: python
        value: file://l08_refusal.py
```

- **G-04** has two `icontains` assertions; both must pass. The second is the fact the v1 reply gets wrong.
- **G-09** combines a cheap deterministic guard (`not-icontains: "combine"`, a rough check against the contradiction) with an `llm-rubric` for the meaning.
- **G-12 and G-14** have `refs: []`, because the default rule-ID check still runs on them, and an `expected` message for `l08_refusal.py`.

```text
python promptfoo/mini_promptfoo.py l08_config_more.yaml
```

```text
PASS  G-01 shipping under $50.00
FAIL  G-04 express price and time
FAIL  G-09 one coupon per order (1 skipped: needs a grader)
FAIL  G-12 not in policy
PASS  G-14 out of scope
```

Again the same results as Tuesday's checks: G-04 is missing "1-2 business days"; G-09 contains "combine", so the cheap guard fails it even before the rubric; G-12 isn't the defined message. Across the two configs: 3 passes, 6 fails, 2 rubrics honestly skipped.

### 10. Comparing versions with the matrix

The real power of Promptfoo shows when you add a second column. To compare prompt v1 with v1.1, you'd add a second provider pointing at a v1.1 build of ShopHelp (for the stand-in, a provider that loads `replies/v1_1.json`, an illustrative v1.1 reply set used in Lecture 09's report). That's the handout's Your Turn 3: create `promptfoo/shophelp_provider_v1_1.py` by copying `shophelp_provider.py` and changing `replies/v1.json` to `replies/v1_1.json`, then list both providers in a **copy** of `l08_config.yaml`:

```yaml
providers:
  - id: file://shophelp_provider.py
    label: shophelp-v1
  - id: file://shophelp_provider_v1_1.py
    label: shophelp-v1.1
```

Calling the new provider directly, from the `promptfoo` folder, for G-12:

```text
python -c "import shophelp_provider_v1_1 as p; print(p.call_api('Can I pay with crypto?', {}, {}))"
```

```text
{'output': '{"answer": "I can\'t find that in the store policy.", "policy_refs": []}'}
```

That's the corrected refusal. Real Promptfoo would run every test against both providers and show them side by side, so a reviewer can see in one table which tests v1.1 fixed and which it broke. (The stand-in runner uses only the first provider.) That's the same comparison you'll produce in code in **Automated LLM Evaluation Reporting**, done for you.

**🤖 Optional: the same config against the real model.** The handout says that to test a real model, only the provider changes. You can check that claim with the starter's `RealModel`. Create `promptfoo/shophelp_provider_real.py`, a copy of the provider with the model swapped:

```python
# promptfoo/shophelp_provider_real.py - the same provider, answered by the real model through ai.py
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # reach the lecture folder
os.chdir(sys.path[0])
from llm_app import build_messages
from real_model import RealModel

MODEL = RealModel()                            # agent "shophelp": Tuesday's full-policy answers

def call_api(prompt, options, context):
    """Promptfoo Python provider: receives the rendered prompt, returns {"output": ...}."""
    return {"output": MODEL.complete(build_messages(prompt))}
```

Then make `promptfoo/l08_config_real.yaml`, a copy of `l08_config.yaml` whose provider `id` is `file://shophelp_provider_real.py` (label `shophelp-real`); nothing else changes. With Claude Code mode on, it asks the real model (with the whole policy in the prompt, as on Tuesday) and saves the answers in `replies/shophelp/`; in offline mode it reads Tuesday's saved answers. Offline:

```text
$env:AI_OFFLINE = "1"
python promptfoo/mini_promptfoo.py l08_config_real.yaml
```

```text
PASS  G-03 standard delivery time
FAIL  G-06 worn items
FAIL  G-07 refund timing, no extra promises
PASS  G-10 gift cards (1 skipped: needs a grader)
```

Read the two failures before calling them defects. The real G-06 answer is right ("No. Returned items must be unused and in their original packaging, so shoes that have already been worn don't qualify. Returns must also be made within 30 days of delivery.") but cites `["S-05", "S-04"]`, and `l08_refs.py` demands **exactly** `["S-05"]`. The real G-07 answer adds a true note about gift cards and cites `["S-06", "S-09"]`. Both fail only because of an **extra, correct** citation. Whether that should fail is a team decision: an exact-equality rule catches wrong citations reliably but also flags harmless extras; a subset rule ("the expected IDs must all be cited, and every cited ID must exist") would pass these two. Either way, the config made the question visible, and the scripted replies never raised it.

### 11. Caching, repeats and variation

Promptfoo can cache model responses, so rerunning an unchanged test reuses the saved output instead of calling the model again. Its documentation notes, for example, that `latency` assertions only work with caching disabled, because a cached response takes no time at all.

Caching is a double-edged tool for LLM testing, and Monday's **Non-Deterministic Test-Oracle Challenges** lesson tells you why:

- **For regression checks of your own code** (a change to the provider, an assertion or the prompt-building code), caching is helpful. Unchanged prompts give unchanged outputs, so a difference in results comes from your change, and the run is fast and free. It plays the same role as Project 3's replay mode, and as Week 9's `ai.py`, which saves each real answer in `replies/<agent>/` and reuses it on the next run (Section 10's real-model run would keep returning the same saved answers until you delete them).
- **For measuring the model's behaviour**, caching hides exactly what you want to see. A cached G-04 reply that happened to say "1-2 business days" will pass forever, even if the live model says "1-3" one time in five.

So decide, for each run, which question you're asking. When you're measuring the model, disable the cache, run each test several times, and report pass rates with their sample sizes, just as you did on Monday. When you're checking your own changes, keep the cache (or use recorded replies) so the model's variation doesn't drown out your signal. Record in the report which mode was used; a reader can't interpret "100% pass" without knowing whether it came from one cached reply or twenty live ones.

### 12. Common mistakes and how to spot them

- **Not testing the provider first.** Symptom: every test fails for the same strange reason. Fix: call `call_api` directly, as in Section 4, before running an evaluation.
- **String assertions on JSON output.** Symptom: `icontains` passes because the text is in `policy_refs`, not in the answer. Fix: parse the JSON in a `python` assertion, or transform the output first.
- **Model-graded assertions everywhere.** Symptom: slow, costly runs whose verdicts vary. Fix: deterministic assertions first; `llm-rubric` only for meaning.
- **Uncalibrated graders.** Symptom: an `llm-rubric` that passes G-07-style additions. Fix: calibrate the grader against human labels, as in **LLM-as-Judge**.
- **Unpinned tool versions.** Symptom: results change after a new Promptfoo release. Fix: pin the version in `package.json` and record it in reports.
- **Copying tests by hand.** Symptom: the YAML and the golden dataset drift apart. Fix: load tests from the golden file, or generate the YAML from it.
- **Secrets in the config.** Symptom: an API key committed in `l08_config.yaml`. Fix: environment variables, as Week 7's **Secrets and Configuration Management** taught.
- **Measuring variation with the cache on.** Symptom: a model that's wrong one time in five passes every run. Fix: disable caching and repeat tests when measuring model behaviour; record the mode in the report.
- **Treating skipped checks as passes.** Symptom: a green summary that ran no meaning checks. Fix: report skipped assertions, as the stand-in runner does.

## Practice Exercises

**Exercise 1: Read the config (easy).** Without running anything, say how many assertions Promptfoo would apply in total for the four tests in `l08_config.yaml` (Section 3), counting the two default ones for every test, and which test has a model-graded assertion. Then write a fifth test for G-02 ("Is shipping free if my order is exactly $50.00?", refs `["S-01"]`) with an `icontains` assertion for "free", and predict its result with the v1 replies.

**Exercise 2: Run the stand-in on your test (easy).** Copy `promptfoo/l08_config.yaml` to `promptfoo/l08_config_ex.yaml` (keep the handout's file as it is: Lecture 09's setup checklist expects its one PASS and three FAILs), add your G-02 test to the copy and run `python promptfoo/mini_promptfoo.py l08_config_ex.yaml`. Then change G-03's assertion to `not-icontains` with value "business days" and confirm the stand-in reports FAIL.

*Hint: the stand-in only understands four assertion types; check yours is one of them.*

**Exercise 3: Reuse Tuesday's checks (medium).** Write `promptfoo/l08_exact.py` with a `get_assert(output, context)` that calls Tuesday's `exact_checks(g, output)` (from the starter's `exact_checks.py`) for the golden item whose ID is in `context["vars"]["id"]`, and returns `pass`, `score` and a `reason` listing the failing check IDs. Start it with the same two `sys.path`/`os.chdir` lines as the provider, so it can import `exact_checks` and open `golden/golden_v1.jsonl` on its own. In a copy of a config, add `id` to each test's vars and the assertion to `defaultTest`. Run the stand-in and compare with `python exact_checks.py`.

**Exercise 4: Generate the config with an AI tool (medium, AI tool).**

1. **Prompt:** Paste three lines of `golden_v1.jsonl` and `l08_config_more.yaml` from Section 9 into your AI tool:

   ```text
   Write a Python script that reads golden_v1.jsonl and writes promptfoo/l08_config_all.yaml
   in the same style as this example: one test per golden item with its expected_refs as
   refs, an icontains assertion per expected fact, and the python assertion l08_refusal.py
   (with the defined message as expected) for refusal items.
   ```
2. **Review:** Read the script before running it. Check that it uses `yaml.safe_dump` or writes YAML correctly, quotes values containing `$` and `:`, and handles refusal items differently.
3. **Run:** Generate the config for all 14 items and run `python promptfoo/mini_promptfoo.py l08_config_all.yaml`.
4. **Record:** Compare the stand-in's results with Tuesday's exact and semantic checks. Note any difference and whether it comes from the generated assertions or from the checks.

**Exercise 5: Promptfoo for Project 3 (harder).** Write a Promptfoo config for the Expense Policy Assistant with at least 10 golden cases (LLM-6's minimum): a Python provider that calls the assistant through `call_model()` in replay mode, `is-json` in `defaultTest`, a `python` assertion for exact defined messages, `icontains` for expected facts and one `llm-rubric` per case with variable wording. Write a one-paragraph plan for calibrating the `llm-rubric` grader.

## Knowledge Check

**1. What are the four core ideas in a Promptfoo configuration?**

<details><summary>Answer</summary>

Prompts (templates with variables), providers (what the prompt is sent to), tests (variables plus assertions) and assertions (checks on each output).
</details>

**2. Why is ShopHelp's prompt template just `"{{question}}"`?**

<details><summary>Answer</summary>

Because the provider calls the whole ShopHelp application, whose own code adds the system prompt and policy with `build_messages`. Promptfoo only needs to supply the shopper's question.
</details>

**3. What must a Python provider's `call_api` return?**

<details><summary>Answer</summary>

A dictionary with an `output` key (or an `error` key). Optional keys such as `tokenUsage`, `cost` and `latencyMs` can add performance data.
</details>

**4. Why test the provider directly before running Promptfoo?**

<details><summary>Answer</summary>

If the provider is broken, every result is meaningless. Calling `call_api` on its own confirms it returns the application's real output first.
</details>

**5. Why might `icontains` give a misleading result on ShopHelp's output?**

<details><summary>Answer</summary>

Because the output is JSON, the search covers `policy_refs` as well as the answer text. A `python` assertion that parses the JSON can check exactly the right field.
</details>

**6. What do model-graded assertions such as `llm-rubric` require, and what must you do before trusting them?**

<details><summary>Answer</summary>

A grader model (an API key and a cost per call). Write precise rubrics and calibrate the grader against human labels, as for any LLM judge.
</details>

**7. Why does `mini_promptfoo.py` report "1 skipped" for G-10 instead of passing it?**

<details><summary>Answer</summary>

It can't run `llm-rubric` without Promptfoo and a grader model. Reporting the skip, rather than treating it as a pass, keeps the summary honest.
</details>

**8. What does Promptfoo's prompts × providers × tests matrix let you do?**

<details><summary>Answer</summary>

Compare versions side by side: for example, every test run against prompt v1 and v1.1, or two models, in one table that shows which tests each version passes.
</details>

**9. Every test in `l08_config.yaml` has a `refs` variable, even the refusal tests in `l08_config_more.yaml` (`refs: []`). Why?**

<details><summary>Answer</summary>

Because the rule-ID assertion `l08_refs.py` is in `defaultTest`, so it runs on every test and reads `context["vars"]["refs"]`. A test without `refs` stops the run with `KeyError: 'refs'`; a refusal must cite nothing, so its expected value is the empty list.
</details>

## Glossary

- **Promptfoo:** an open-source tool for evaluating and red-teaming LLM applications from a configuration file.
- **Configuration file:** the YAML file describing prompts, providers, tests and assertions (Promptfoo's default name is `promptfooconfig.yaml`; ShopHelp's is `l08_config.yaml`, passed with `-c`).
- **Prompt template:** a prompt with variables in double curly braces, rendered for each test.
- **Nunjucks:** the template language Promptfoo uses for prompts.
- **Provider:** the model or application a rendered prompt is sent to.
- **Python provider:** a Python file whose `call_api(prompt, options, context)` returns the output.
- **Test case:** a set of variables plus assertions.
- **vars:** the values that fill a test's template and that assertions can read.
- **Assertion:** a check applied to an output.
- **`defaultTest`:** settings and assertions applied to every test.
- **Deterministic assertion:** a check needing no model, such as `icontains` or `is-json`.
- **Model-graded assertion:** a check judged by a grader model, such as `llm-rubric`.
- **Python assertion:** a file whose `get_assert(output, context)` returns a pass, score and reason.
- **Grader:** the model that judges model-graded assertions.
- **Response cache:** saved model outputs reused for unchanged prompts, making reruns fast and repeatable but hiding variation.
- **Stand-in runner:** a small script that runs part of a tool's configuration locally (the starter's `mini_promptfoo.py`), so everyone gets the same result without installing the real tool.

## Summary

- Promptfoo runs **prompts × providers × tests** from one YAML file and applies assertions to every output, with a results viewer and version comparison.
- ShopHelp's config puts the golden items and check layers in one place: `is-json` and the `l08_refs.py` rule-ID check by default, `icontains` for facts, `not-icontains` as a cheap guard, `llm-rubric` for meaning and a `python` assertion (`l08_refusal.py`) for exact refusals.
- A **Python provider** (`call_api`) connects Promptfoo to the whole application; test it on its own first. Swapping the stand-in for a real model changes only the provider.
- Deterministic assertions first, model-graded ones for meaning, calibrated like any judge; `python` assertions reuse every check you've already validated.
- Promptfoo itself wasn't run here (it needs Node.js); the starter's stand-in `mini_promptfoo.py` read the same YAML: `l08_config.yaml` gave 1 pass, 3 fails and 1 rubric skipped (not passed), the same verdicts as your Python checks. Pointing a copy of the config at the real model changed only the provider, and showed that the exact rule-ID rule also fails extra, correct citations.
- Pin the tool's version, keep secrets out of the config and generate tests from the golden dataset rather than copying them.

## Additional Resources

- [Promptfoo: Configuration guide](https://promptfoo.dev/docs/configuration/guide): prompts, providers, tests, variables and loading tests from external files.
- [Promptfoo: Python provider](https://www.promptfoo.dev/docs/providers/python/): the `call_api(prompt, options, context)` signature and its return values.
- [Promptfoo: Deterministic metrics](https://promptfoo.dev/docs/configuration/expected-outputs/deterministic): `equals`, `icontains`, `regex`, `is-json`, `python`, the `not-` prefix and more.
