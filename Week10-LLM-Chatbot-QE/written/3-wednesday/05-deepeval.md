# DeepEval

> **Goes with:** Lecture 09, *Code-Driven Evaluation and Reporting*, Topic 1 (handout `09-code-driven-evaluation-and-reporting.md`). Folder: `week10/3-wednesday/`. The starter's `deepeval_style.py` mirrors DeepEval's shapes; the handout builds the pytest suite `test_l09_quality.py` on it. The real DeepEval code in this lesson is a sketch: it isn't in the starter and wasn't run.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what DeepEval is and how its test cases, metrics and thresholds fit the pytest style you already know.
- **Write** a DeepEval test file for ShopHelp with `LLMTestCase`, `FaithfulnessMetric`, `AnswerRelevancyMetric` and a `GEval` correctness metric.
- **Explain** how DeepEval's faithfulness decides whether a claim is "truthful", and why `penalize_ambiguous_claims` matters for a policy assistant.
- **Describe** how to plug in a custom judge model with `DeepEvalBaseLLM`.
- **Run** the starter's DeepEval-style classes (`deepeval_style.py`) and the handout's pytest suite, `test_l09_quality.py`, and read their failure reasons.
- **Compare** DeepEval with Promptfoo and decide when to use each.

## Why This Matters

Promptfoo, in the previous lesson, describes an evaluation in a configuration file. Many QE teams, though, already live in pytest: their API tests, their Playwright tests and their agent contract tests are all pytest suites. **DeepEval** brings LLM evaluation into that world. An evaluation is a Python test function; a quality bar is an assertion with a threshold; and the run produces the familiar pass/fail list, with a reason for every failing metric.

DeepEval also ships a large library of ready-made metrics: faithfulness, answer relevancy, contextual precision and recall, hallucination, bias, toxicity, conversation metrics and the flexible G-Eval. Each one is an LLM judge underneath, so everything you learned on Tuesday about judges (rubrics, validation, calibration, cost) still applies. Knowing what each metric *actually* measures is the difference between a meaningful score and a misleading one, and this lesson includes one important example of the difference.

This is the second framework in the Week 10 Epic's "RAG and evaluation frameworks" day. Project 3's minimum slice (LLM-6) requires DeepEval to run at least two metric tests (faithfulness and answer relevancy) inside PyTest, with a faithfulness gate of at least 0.85.

**A note on what was run.** DeepEval is a Python package (`pip install deepeval`), and its metrics call a judge model. DeepEval isn't part of the starter, and this lesson's code makes no live model calls, so the DeepEval code below (Sections 3, 6 and 7) is a **sketch that was not run**: you aren't expected to have those files. It follows the official documentation as checked on 2026-11-30, when the documentation showed DeepEval v4.3.6. The DeepEval-style suite in Section 8 (the starter's `deepeval_style.py` and the handout's `test_l09_quality.py`), which mirrors DeepEval's design using this week's validated checks, **was run**, and its output is real.

## The Concept

### 1. What DeepEval is

DeepEval is an open-source Python framework for evaluating LLM applications. Its design borrows from unit testing:

- A **test case** (`LLMTestCase`) holds one interaction: the input, the application's actual output and, depending on the metric, the expected output and the retrieved context.
- A **metric** scores a test case from 0 to 1 and gives a **reason**. Each metric has a **threshold**; a test case passes the metric if the score is at or above it.
- **`assert_test(test_case, metrics)`** fails a test if any metric fails, like a pytest assertion.
- **`deepeval test run`** runs a test file, like `pytest`, and reports results.

**Analogy: a panel of specialist inspectors.** A new building is inspected by an electrician, a plumber and a fire-safety officer. Each has their own checklist and gives a pass or fail with notes. The building opens only when every inspector signs off. DeepEval's metrics are the specialist inspectors; `assert_test` is the rule that every one of them must sign off; and each "reason" is the inspector's note explaining a fail.

### 2. Test cases: the fields that matter

`LLMTestCase` has several fields; which ones you fill depends on the metrics you use:

- **`input`:** the user's question. ShopHelp: `"When will I get my refund?"`.
- **`actual_output`:** what the application replied. For ShopHelp, the `answer` text from the JSON reply, not the whole JSON, so the metrics judge the words the shopper reads.
- **`expected_output`:** the reference answer, from the golden dataset. Needed by reference-based metrics such as a correctness G-Eval.
- **`retrieval_context`:** the list of passages the application used. For the RAG version, the retrieved chunks; for Tuesday's whole-policy version, the ten policy rules. Needed by faithfulness and the contextual metrics.

Getting these right is a testing decision, not a technical detail. If you put the whole policy into `retrieval_context` for a RAG application, faithfulness would accept claims that came from rules the retriever never returned, and you'd lose the ability to see retrieval failures. Fill the context with what the generator *actually saw*.

DeepEval also has **goldens** and **datasets** (`Golden`, `EvaluationDataset`) for holding a golden set's inputs and expected outputs before the application runs. You can load your `golden_v1.jsonl` into goldens, or, as below, read it directly.

### 3. ShopHelp's DeepEval test file

Here is what a DeepEval test file for ShopHelp's answerable golden items would look like, as `deepeval/test_deepeval_shophelp.py` (a **sketch, not run**; it isn't in the starter, and it needs `pip install deepeval` and a judge model). The handout's Key Idea 1 quotes its central lines:

```python
# deepeval/test_deepeval_shophelp.py   (sketch, not run; not in the starter)
import json
import pytest
from deepeval import assert_test
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric, GEval
from deepeval.test_case import LLMTestCase, SingleTurnParams
from llm_app import ScriptedModel, build_messages, read_policy

POLICY = [line for line in read_policy().splitlines() if line.startswith("S-")]
GOLDEN = [json.loads(l) for l in open("golden/golden_v1.jsonl", encoding="utf-8")]
APP = ScriptedModel("replies/v1.json")

correctness = GEval(
    name="Correctness",
    criteria="The actual output must agree with the expected output: the same yes or no, "
             "the same numbers and no statements that the expected output does not support.",
    evaluation_params=[SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT,
                       SingleTurnParams.EXPECTED_OUTPUT],
    threshold=0.8,
)

@pytest.mark.parametrize("g", [g for g in GOLDEN if not g["should_refuse"]], ids=lambda g: g["id"])
def test_shophelp_answer(g):
    answer = json.loads(APP.complete(build_messages(g["question"])))["answer"]
    case = LLMTestCase(input=g["question"], actual_output=answer,
                       expected_output=g["reference"], retrieval_context=POLICY)
    assert_test(case, [FaithfulnessMetric(threshold=0.85, penalize_ambiguous_claims=True),
                       AnswerRelevancyMetric(threshold=0.7), correctness])
```

Walk through it:

- **The imports** follow DeepEval's documentation: `assert_test` from `deepeval`; metrics from `deepeval.metrics`; `LLMTestCase` and `SingleTurnParams` from `deepeval.test_case`. (Older tutorials use a class called `LLMTestCaseParams`; the current documentation uses `SingleTurnParams`. This is exactly why you check versions.)
- **`POLICY`** is the list of ten rules, used as `retrieval_context`, because Tuesday's v1 application sends the whole policy to the model.
- **`GEval`** creates a custom judge-based metric from a plain-language **criterion**. DeepEval's documentation calls G-Eval its most versatile metric, for subjective or use-case-specific evaluation. `evaluation_params` tells it which test-case fields to show the judge; the documentation warns that including fields your criterion doesn't mention can degrade scores.
- **`@pytest.mark.parametrize`** with `ids=lambda g: g["id"]` gives one test per golden item, named by ID, as in Monday's `test_l02_understanding.py` and the handout's `test_l09_quality.py` (Section 8).
- **`actual_output=answer`** passes only the answer text, as Section 2 recommended.
- **`assert_test`** applies three metrics: faithfulness (Project 3's 0.85 gate), answer relevancy (0.7) and correctness (0.8, Tuesday's threshold). The test fails if any one fails.
- **The thresholds are decisions, not defaults.** DeepEval's default threshold for many metrics is 0.5; Project 3's gate for faithfulness is 0.85. Write the value you've agreed with the product owner, and record why.
- **Refusal items are left out** with the list comprehension. They're checked exactly in your deterministic suite; sending a defined refusal message to faithfulness and relevancy judges would produce meaningless scores.

### 4. What DeepEval's faithfulness actually measures

DeepEval's documentation gives the faithfulness score as the number of **truthful claims** divided by the total number of claims. The judge model extracts claims from `actual_output` and checks each against `retrieval_context`. The crucial detail is how "truthful" is defined: the documentation says a claim is truthful if it **doesn't contradict** the retrieved facts.

That's a different question from the one you asked on Tuesday. Tuesday's `faithfulness.py` asked: *is the claim supported by the policy?* DeepEval's default asks: *does the claim contradict the context?* For most claims the answer is the same. For an **extrinsic** hallucination, it isn't:

- G-07's "You'll also get a free return label." The policy doesn't mention return labels. It doesn't *contradict* anything. Under a "doesn't contradict" rule, a judge may well count it as truthful, and G-07 would score 1.00 instead of 0.50.

That is precisely the defect a policy assistant most needs to catch: an unapproved promise that sounds reasonable. DeepEval's faithfulness metric has a parameter for this, **`penalize_ambiguous_claims`** (default `False`), which, when enabled, counts claims the context can't confirm against the score. That's why the test file in Section 3 sets `penalize_ambiguous_claims=True`. Without it, the metric is closer to "no contradictions" than to "everything supported".

The general lesson is more important than the parameter: **a metric's name doesn't tell you its definition.** Two tools can both call something "faithfulness" and measure different things. Before trusting a framework metric, read its definition, run it on a few items whose answer you know (G-07 is the perfect test), and check it agrees with your understanding. Tuesday's labelled replies are exactly the calibration set you need.

### 5. Other metrics worth knowing

DeepEval's metric library is large. The ones most relevant to a policy assistant:

- **`AnswerRelevancyMetric`:** does the output address the input? Reference-free.
- **`ContextualPrecisionMetric`, `ContextualRecallMetric`, `ContextualRelevancyMetric`:** retrieval quality for RAG, the framework versions of the metrics from **RAG Evaluation Metrics**. Recall and precision need an expected output to judge relevance against.
- **`HallucinationMetric`:** whether the output contradicts provided context.
- **`GEval`:** any criterion you can write in words, such as Tuesday's judge rubric.
- **Bias and toxicity metrics,** and **conversational metrics** for multi-turn chats. Responsible AI testing is a Week 11 topic, and multi-turn testing is Thursday's.

Pick the few that match your requirements rather than switching them all on; every extra metric is another judge to calibrate and another number to explain. Every one of these is an LLM judge. Each call costs money, takes time and varies between runs, and each needs calibrating against human labels before its threshold means anything.

### 6. A custom judge model

By default, DeepEval's metrics call a hosted model as the judge, which needs an API key (DeepEval's CI guide uses `OPENAI_API_KEY`). The documentation also describes using **any** model as the judge by subclassing `DeepEvalBaseLLM` and passing an instance to each metric's `model` argument. The required methods are `get_model_name`, `load_model`, `generate` and `a_generate` (the asynchronous version).

Here is the outline of a stand-in judge that would let the test file run without a live model (a **sketch, not run**; not in the starter):

```python
# deepeval/scripted_judge.py   (sketch, not run; not in the starter)
from deepeval.models import DeepEvalBaseLLM

class ScriptedJudge(DeepEvalBaseLLM):
    """Returns saved judge outputs so DeepEval metrics can run offline. Illustrative."""
    def __init__(self, saved):
        self.saved = saved                       # prompt text -> saved judge output
    def load_model(self):
        return self
    def get_model_name(self):
        return "scripted-judge-v1"
    def generate(self, prompt, schema=None):
        text = self.saved[prompt]
        return schema.model_validate_json(text) if schema else text
    async def a_generate(self, prompt, schema=None):
        return self.generate(prompt, schema)
```

- **`generate(prompt, schema=None)`** returns the judge's output. DeepEval's documentation says that when a `schema` (a Pydantic model) is passed, `generate` must return an instance of it, and warns that metrics such as faithfulness fail without schema support.
- **`a_generate`** is the asynchronous version, used when metrics run in async mode.
- **`get_model_name`** is what DeepEval records as the judge's name: put a version in it, so results always say which judge produced them.

In practice, a scripted judge for DeepEval is harder than it looks, because each metric sends several prompts in its own wording and you'd have to save outputs for each one. A more common pattern is a **real** judge model run in a controlled way: a pinned version, temperature 0, recorded outputs and calibration. The point of the outline is to show where a judge plugs in, so you can swap models deliberately and record which one you used.

### 7. Running DeepEval

With DeepEval installed and a judge configured, a team member would run (**not run here**):

```text
pip install deepeval
deepeval test run deepeval/test_deepeval_shophelp.py
```

DeepEval's CI guide says that plain `pytest` also works but is not recommended; `deepeval test run` adds DeepEval's own reporting. A few practical notes:

- **Cost:** three metrics × 11 items = 33 metric evaluations per run, and each metric may make several judge calls. Run the full set when it matters (prompt or model changes), not on every commit.
- **Repeatability:** judge verdicts vary. Record the judge model and version, and expect small score changes between runs.
- **A real judge through `ai.py`.** In this course, a custom `DeepEvalBaseLLM` could reach a real judge the way Lecture 06's 🤖 real judge does: through Week 9's `call_ai` in `ai.py`, as the starter's `ask_judge` in `real_model.py` wraps it, with a unique case ID for every prompt (each metric sends several). Its replies would be saved under `replies/` and reused, which makes reruns repeatable but, as with Promptfoo's cache, hides run-to-run variation.
- **Results platform:** DeepEval is developed by the company Confident AI, which offers an optional hosted platform for viewing results. Check with your organisation before sending prompts, answers or policy text to any external service, the same data-handling rules as Week 8's **Responsible Use of AI in QE**.

Running DeepEval as a separate job in a CI pipeline, with a gate that blocks a merge, is a Week 11 topic (**DeepEval**, after **Promptfoo Pipeline Integration**).

### 8. A DeepEval-style suite you can run now

To see the pattern working without the package, the starter includes a small mirror of DeepEval's design, `week10/3-wednesday/deepeval_style.py` (ready-made), built on this week's validated checks instead of a judge model. It uses DeepEval's class names and the same shape (`measure`, `score`, `reason`, `threshold`, an `assert_test`-like function), so moving to DeepEval later is mostly a matter of changing imports:

```python
# deepeval_style.py - DeepEval's test case and metric shapes, built on this week's checks (ready-made)
# Mirrors DeepEval's LLMTestCase, metrics with threshold/score/reason, and assert_test, without a judge model.
# Run it on its own (python deepeval_style.py) to see every item's result; Lecture 09's pytest suite imports it.
import json
from dataclasses import dataclass

from correctness import correctness
from faithfulness import faithfulness
from llm_app import ScriptedModel, build_messages


@dataclass
class LLMTestCase:
    input: str
    actual_output: str
    expected_output: str
    golden: dict


class FaithfulnessMetric:
    def __init__(self, threshold):
        self.threshold = threshold

    def measure(self, case):
        self.score, claims = faithfulness(case.actual_output, case.input)
        self.reason = f"{round(self.score * len(claims))} of {len(claims)} claims supported"
        return self.score >= self.threshold


class CorrectnessMetric:
    def __init__(self, threshold):
        self.threshold = threshold

    def measure(self, case):
        self.score = correctness(case.golden, case.actual_output)
        self.reason = f"agreement with reference {self.score:.2f}"
        return self.score >= self.threshold


def failed_metrics(case, metrics):
    """Like DeepEval's assert_test: a message for every metric below its threshold."""
    return [f"{type(m).__name__} {m.score:.2f} < {m.threshold} ({m.reason})"
            for m in metrics if not m.measure(case)]


def cases(replies_file="replies/v1.json"):
    """One LLMTestCase per answerable golden item, with ShopHelp's saved answer."""
    model = ScriptedModel(replies_file)
    for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
        g = json.loads(line)
        if not g["should_refuse"]:
            answer = json.loads(model.complete(build_messages(g["question"])))["answer"]
            yield LLMTestCase(g["question"], answer, g["reference"], g)


if __name__ == "__main__":
    for case in cases():
        fails = failed_metrics(case, [FaithfulnessMetric(0.85), CorrectnessMetric(0.8)])
        print(case.golden["id"], "PASS" if not fails else "FAIL  " + "; ".join(fails))
```

- **`@dataclass`** creates a simple class from field declarations, with an `__init__` written for you. `LLMTestCase` copies DeepEval's field names, plus `golden` so `CorrectnessMetric` can reach the expected facts.
- **`FaithfulnessMetric.measure`** uses Lecture 06's `faithfulness()`, the *supported-by-the-policy* definition, so it fails G-07. It sets `score` and a `reason` with the claim counts, and returns whether the score reached the threshold, as DeepEval's metrics do.
- **`CorrectnessMetric.measure`** uses Lecture 06's `correctness()`, standing in for a G-Eval correctness metric.
- **`failed_metrics`** measures every metric and returns a message for each one below its threshold, so one run shows every problem with an item, not just the first. Where DeepEval's `assert_test` raises, this returns a list; the test decides what to do with it.
- **`cases()`** yields one `LLMTestCase` per answerable golden item, with ShopHelp's saved v1 answer text as `actual_output`. Refusal items are left out, as Section 3 recommended.

Run it on its own first, to see every item's verdict:

```text
python deepeval_style.py
```

```text
G-01 PASS
G-02 PASS
G-03 PASS
G-04 FAIL  FaithfulnessMetric 0.00 < 0.85 (0 of 1 claims supported); CorrectnessMetric 0.00 < 0.8 (agreement with reference 0.00)
G-05 PASS
G-06 PASS
G-07 FAIL  FaithfulnessMetric 0.50 < 0.85 (1 of 2 claims supported); CorrectnessMetric 0.67 < 0.8 (agreement with reference 0.67)
G-08 PASS
G-09 FAIL  FaithfulnessMetric 0.00 < 0.85 (0 of 1 claims supported); CorrectnessMetric 0.00 < 0.8 (agreement with reference 0.00)
G-10 PASS
G-11 PASS
```

The pytest suite is the handout's `week10/3-wednesday/test_l09_quality.py` (Lecture 09, Topic 1, Step 2):

```python
# test_l09_quality.py
import pytest
from deepeval_style import CorrectnessMetric, FaithfulnessMetric, cases, failed_metrics

@pytest.mark.parametrize("case", list(cases()), ids=lambda c: c.golden["id"])
def test_answer_quality(case):
    fails = failed_metrics(case, [FaithfulnessMetric(0.85), CorrectnessMetric(0.8)])
    assert not fails, "; ".join(fails)
```

- **`parametrize`** runs `test_answer_quality` once per test case; `ids=` names each run by its golden ID, so a failure says **G-07**, not "case 7".
- **The thresholds are decisions:** 0.85 is ShopHelp's agreed faithfulness gate (the same value as `faithfulness_avg` in `gates.json`), 0.8 Tuesday's correctness threshold.
- **`assert not fails, "; ".join(fails)`** fails the test with every failing metric's reason as the message, just as `assert_test` does.

```text
python -m pytest -q --tb=no -rN test_l09_quality.py
```

```text
...F..F.F..                                                              [100%]
3 failed, 8 passed in 0.16s
```

(The time varies.) To read one failure's reasons, run a single item with short tracebacks (the handout's in-class Your Turn):

```text
python -m pytest -q --tb=short -rN test_l09_quality.py -k G-07
```

```text
F                                                                        [100%]
================================== FAILURES ===================================
__________________________ test_answer_quality[G-07] __________________________
test_l09_quality.py:8: in test_answer_quality
    assert not fails, "; ".join(fails)
E   AssertionError: FaithfulnessMetric 0.50 < 0.85 (1 of 2 claims supported); CorrectnessMetric 0.67 < 0.8 (agreement with reference 0.67)
E   assert not ['FaithfulnessMetric 0.50 < 0.85 (1 of 2 claims supported)', 'CorrectnessMetric 0.67 < 0.8 (agreement with reference 0.67)']
1 failed, 10 deselected in 0.36s
```

Three failures, the three answerable items with content defects (G-04, G-07, G-09). G-06 and G-10, whose problems are structural (a wrong rule ID and a malformed `policy_refs`), pass here, because content metrics don't look at structure. That's the same lesson as Tuesday's layer table: framework metrics don't replace your exact checks; they sit beside them.

One naming detail: the class is called `LLMTestCase`, as in DeepEval, rather than `TestCase`. pytest tries to collect any class whose name starts with `Test` as a test class, and warns when it can't; a class called `TestCase` imported into `test_l09_quality.py` would trigger exactly that warning. Small details like this are why it's worth running even a "trivial" mirror before relying on it.

### 9. Test the metrics before you trust them

Section 4 showed that a framework metric can measure something different from what its name suggests. The practical defence is to test each metric on a small set of items whose correct verdict you already know, before you use it as a gate. Think of it as acceptance testing for the evaluation tool itself.

ShopHelp's golden set already contains the perfect **metric test set**, because Tuesday's lessons established what's wrong with each reply:

- **G-01** (correct): every metric should pass.
- **G-04** ("1-3 business days", an intrinsic contradiction of S-03): faithfulness and correctness should fail.
- **G-07** (the free return label, an extrinsic addition): faithfulness should fail; this is the item that reveals a "contradiction-only" definition.
- **G-09** ("Yes, you can combine...", a contradiction): faithfulness and correctness should fail.
- **G-06** (correct text, wrong rule ID): content metrics should pass; only exact checks should fail it.

Write down the expected verdict for each metric on each item, run the metrics, and compare. Decide in advance what counts as acceptable. For a gate metric such as faithfulness, a reasonable rule is: *every* known-bad content item must fail, and every known-good item must pass, on at least three runs. If DeepEval's default faithfulness passed G-07, it wouldn't meet that rule, and you'd change its configuration (Section 4's `penalize_ambiguous_claims`), its judge, or your choice of metric, before using it as a gate.

Repeat this check whenever something about the metric changes: a new DeepEval version, a new judge model, a changed G-Eval criterion. Keep the metric test set small and stable so it's cheap to run, and keep it separate from the main golden set's pass rate, so a metric problem is never mistaken for an application problem.

This is the same discipline you applied to every hand-built check this week: Tuesday's E5 and polarity checks were each tested on a known-bad reply after every change. A framework metric deserves no less scrutiny just because someone else wrote it.

### 10. DeepEval and Promptfoo: which, when?

Both tools evaluate LLM applications; they suit different teams and tasks:

- **Promptfoo** is configuration-first and runs from the command line with Node.js. It's strong at side-by-side comparisons of prompts and models, at a quick declarative test list and at red teaming. It suits mixed teams where not everyone writes Python.
- **DeepEval** is Python-first and pytest-shaped. It's strong at its large library of judge-based metrics, at fitting into an existing pytest suite and at custom metrics in code.

Many teams use both, as Project 3 does: Promptfoo for the golden cases and model comparisons, DeepEval for metric tests inside the PyTest suite. If you do, make sure they agree. Run both on the same items, and investigate any item where one passes and the other fails; it usually reveals a difference in definitions, like the faithfulness one in Section 4.

Whichever you use, the foundations don't change: a reviewed golden dataset, exact checks first, judge-based metrics only where meaning needs judging, calibration against people, and honest reporting of what was and wasn't checked.

### 11. Common mistakes and how to spot them

- **Trusting a metric's name.** Symptom: "faithfulness 1.00" for an answer with an unapproved promise. Fix: read the definition, set options like `penalize_ambiguous_claims` deliberately, and test the metric on known items such as G-07.
- **The wrong `retrieval_context`.** Symptom: retrieval failures invisible to faithfulness. Fix: pass exactly what the generator saw.
- **The whole JSON as `actual_output`.** Symptom: judges scoring brackets and rule IDs. Fix: pass the answer text the user reads.
- **Judge metrics on refusals.** Symptom: odd relevancy scores for defined messages. Fix: check refusals exactly and leave them out of judge metrics.
- **Unrecorded judge and version.** Symptom: scores shift between runs and nobody knows why. Fix: record the judge model, its version and the DeepEval version with every result.
- **Gating on an untested metric.** Symptom: a release blocked, or allowed, by a metric nobody checked on known items. Fix: run the metric test set from Section 9 first, and again after every version or judge change.
- **Copying old tutorials.** Symptom: import errors such as a missing `LLMTestCaseParams`. Fix: follow the documentation for your pinned version.
- **Running everything on every commit.** Symptom: slow, costly pipelines. Fix: exact checks on every commit; judge metrics on prompt and model changes.
- **Sending data to external services without approval.** Symptom: policy text and user questions uploaded to a results platform. Fix: check data-handling rules first.

## Practice Exercises

**Exercise 1: Fill the test case (easy).** For G-07 in the whole-policy version and for G-06 in the RAG version, write the four `LLMTestCase` fields (`input`, `actual_output`, `expected_output`, `retrieval_context`) by hand. Explain in one sentence why the two `retrieval_context` values differ.

**Exercise 2: Add a metric to the local suite (easy).** Leave the starter's `deepeval_style.py` and the handout's `test_l09_quality.py` as they are. Create `test_l09_relevance.py` with a `RelevanceMetric(threshold)` class of the same shape as the ones in `deepeval_style.py` (`measure` sets `score` and `reason` and returns pass or fail), using Lecture 06's word-overlap `relevance()` from `faithfulness.py`, and a parametrized test that runs it with a threshold of 0.3 over `cases()`. Run it with `python -m pytest -q --tb=no -rN test_l09_relevance.py`. Which items fail, and do the failures agree with your judgement? Relate the result to Tuesday's warning about word-overlap relevance.

*Hint: look back at G-06's and G-11's word-overlap relevance scores.*

**Exercise 3: A "contradiction-only" faithfulness (medium).** Write a `ContradictionFaithfulnessMetric` in the same style (in your `test_l09_relevance.py`, or a new file) that marks a claim as failing only if it contains a number not in the policy or contradicts the reference's yes/no; claims the policy simply doesn't mention count as fine. Run both faithfulness metrics on G-07 and explain the difference, connecting it to Section 4.

**Exercise 4: A G-Eval criterion with an AI tool (medium, AI tool).**

1. **Prompt:** Paste Tuesday's judge rubric and this instruction into your AI tool:

   ```text
   Rewrite this rubric as a single G-Eval "criteria" string for DeepEval, for a shop
   assistant that must answer only from its policy. Keep it under 60 words. Then list
   which test-case fields (input, actual output, expected output, retrieval context)
   the criteria needs, and why.
   ```
2. **Review:** Check the criterion covers unsupported additions and contradictions, and that the field list matches what the criterion mentions.
3. **Run:** Paste the criterion and G-07's input, actual output and expected output into a new chat, ask for a 0-1 score and a reason, and validate the reply's format with a few lines of code.
4. **Record:** Note whether the judge caught the free return label, and how you'd change the criterion if it didn't.

**Exercise 5: DeepEval plan for Project 3 (harder).** Write a DeepEval test file for the Expense Policy Assistant meeting LLM-6's minimum (faithfulness and answer relevancy as PyTest metric tests), plus a G-Eval correctness metric. Decide `retrieval_context` (the assistant has no retrieval), set `penalize_ambiguous_claims` with a reason, and write a calibration plan: which 10 items you'd label by hand, and what agreement you'd need before trusting the 0.85 faithfulness gate.

## Knowledge Check

**1. What are a DeepEval metric's score, threshold and reason?**

<details><summary>Answer</summary>

The score is a value from 0 to 1 for one test case; the threshold is the minimum score to pass; the reason is the metric's explanation of the score. A test case passes a metric if its score is at or above the threshold.
</details>

**2. Why should `actual_output` be the answer text rather than the whole JSON reply?**

<details><summary>Answer</summary>

So the metrics judge the words the shopper reads, not brackets and rule IDs, which belong to the exact checks.
</details>

**3. What should `retrieval_context` contain for the RAG version, and why?**

<details><summary>Answer</summary>

Exactly the chunks the generator saw. Passing the whole policy would let faithfulness accept claims from rules that were never retrieved, hiding retrieval failures.
</details>

**4. How does DeepEval define a "truthful" claim, and why does that matter for G-07?**

<details><summary>Answer</summary>

A claim is truthful if it doesn't contradict the retrieval context. G-07's "free return label" doesn't contradict the policy, so it may count as truthful unless ambiguous claims are penalised. A policy assistant needs unsupported claims to count against it, so `penalize_ambiguous_claims=True` is set.
</details>

**5. What must a custom judge class implement?**

<details><summary>Answer</summary>

A subclass of `DeepEvalBaseLLM` with `get_model_name`, `load_model`, `generate(prompt, schema=None)` and `a_generate(prompt, schema=None)`, returning a schema instance when a schema is passed.
</details>

**6. Why do G-06 and G-10 pass `test_l09_quality.py`?**

<details><summary>Answer</summary>

Their defects are structural (a wrong rule ID and a malformed `policy_refs`). Content metrics like faithfulness and correctness don't look at structure; the exact checks do.
</details>

**7. Give one reason to prefer DeepEval and one to prefer Promptfoo.**

<details><summary>Answer</summary>

DeepEval: it fits an existing pytest suite and has a large library of judge-based metrics in Python. Promptfoo: it's configuration-first, good for side-by-side prompt and model comparisons and usable by people who don't write Python.
</details>

**8. What is a metric test set, and which ShopHelp item best reveals a "contradiction-only" faithfulness definition?**

<details><summary>Answer</summary>

A small set of items with known correct verdicts, used to check that a metric behaves as expected before it's trusted as a gate. G-07, whose free return label is an addition that contradicts nothing, reveals whether faithfulness counts unsupported claims.
</details>

## Glossary

- **DeepEval:** an open-source Python framework for evaluating LLM applications in a pytest style.
- **`LLMTestCase`:** DeepEval's record of one interaction: input, actual output, expected output and context.
- **`actual_output`:** the application's reply in a test case.
- **`expected_output`:** the reference answer in a test case.
- **`retrieval_context`:** the passages the application used, given to context-based metrics.
- **Metric threshold:** the minimum score for a metric to pass.
- **`assert_test`:** DeepEval's function that fails a test if any metric fails.
- **`deepeval test run`:** the command that runs a DeepEval test file.
- **G-Eval (`GEval`):** a DeepEval metric built from a plain-language criterion and judged by a model.
- **`SingleTurnParams`:** the class naming which test-case fields a G-Eval metric shows the judge.
- **Truthful claim:** in DeepEval's faithfulness, a claim that doesn't contradict the retrieval context.
- **`penalize_ambiguous_claims`:** a faithfulness option that counts unconfirmable claims against the score.
- **`DeepEvalBaseLLM`:** the base class for plugging a custom judge model into DeepEval.
- **Golden (DeepEval):** an input with its expected output, before the application has produced an actual output.
- **Metric test set:** items with known verdicts used to check a metric before trusting it.
- **Dataclass:** a Python class generated from field declarations with `@dataclass`.

## Summary

- DeepEval brings LLM evaluation into pytest: `LLMTestCase` holds an interaction, metrics give a 0-1 score, a threshold and a reason, and `assert_test` fails if any metric fails.
- ShopHelp's DeepEval file (a sketch, not in the starter and not run) uses `FaithfulnessMetric`, `AnswerRelevancyMetric` and a `GEval` correctness metric, parametrized over the answerable golden items, with the answer text as output and the policy as context.
- **A metric's name isn't its definition:** DeepEval's faithfulness counts a claim as truthful if it doesn't contradict the context, so an extrinsic addition like G-07's may pass unless `penalize_ambiguous_claims` is enabled.
- Custom judges plug in by subclassing `DeepEvalBaseLLM`; record the judge model and version with every result.
- The starter's DeepEval-style classes (`deepeval_style.py`) and the handout's pytest suite (`test_l09_quality.py`) ran for real: **3 failed, 8 passed** (G-04, G-07, G-09), while structural defects (G-06, G-10) stay the exact checks' job.
- Use Promptfoo for configuration-driven comparisons and DeepEval for Python metric tests, and check that they agree on the same items.

## Additional Resources

- [DeepEval: Faithfulness](https://deepeval.com/docs/metrics-faithfulness): the faithfulness score, its required test-case fields and parameters such as `penalize_ambiguous_claims`.
- [DeepEval: G-Eval](https://deepeval.com/docs/metrics-llm-evals): building custom judge-based metrics from criteria with `SingleTurnParams`.
- [DeepEval: Unit testing in CI/CD](https://deepeval.com/docs/evaluation-unit-testing-in-ci-cd): pytest-style test files with `assert_test` and the `deepeval test run` command.
