"""A scripted stand-in for the model, so run_agent.py works offline (--fake).

It reads the story and criteria from the prompt and writes test cases the way
a model might, including two mistakes real models often make, so you can watch
validation catch them:

- a story with one criterion gets test cases for a criterion 2 that does not exist;
- a story with five or more criteria stops after criterion 4.

Vague words ("fast", "relevant", "handles errors") become open questions, and
criteria with a numeric range get an extra boundary test case.

It is a TEST DOUBLE: it proves the pipeline (render, parse, validate, save),
not whether a model writes good tests. Run without --fake to use Claude Code.
"""
import json
import re

VAGUE = {"fast": "What response time counts as 'fast'?",
         "relevant": "How is 'relevant' measured?",
         "handles errors": "Which errors must be handled, and what should the user see?"}


def fake_llm(prompt: str, system: str | None = None, temperature: float = 0.0) -> str:
    story = prompt.split("User story:\n", 1)[1].split("\n\n", 1)[0]
    block = prompt.split("Acceptance criteria:\n", 1)[1].split("\n\n", 1)[0]
    criteria = [re.sub(r"^\d+\.\s*", "", line) for line in block.splitlines()]

    numbers = list(range(1, len(criteria) + 1))
    if len(criteria) == 1:
        numbers.append(2)             # mistake: invents a second criterion
    if len(criteria) >= 5:
        numbers = numbers[:4]         # mistake: runs out before the last criterion

    cases = []
    for number in numbers:
        text = criteria[number - 1] if number <= len(criteria) else story
        kinds = ["positive", "negative"]
        if re.search(r"\d+ to \d+", text):
            kinds.append("negative")  # an extra boundary case for ranges
        for kind in kinds:
            cases.append({"id": f"TC-{len(cases) + 1:03d}",
                          "title": f"{kind.capitalize()} check: {text[:40]}",
                          "covers_criterion": number, "type": kind,
                          "steps": ["Open the page", f"Exercise: {text}"],
                          "expected_result": "Behaves as the criterion states" if kind == "positive"
                          else "The invalid action is refused with a clear message",
                          "priority": "high" if kind == "positive" else "medium"})

    everything = (story + " " + " ".join(criteria)).lower()
    questions = [q for word, q in VAGUE.items() if word in everything]
    return json.dumps({"test_cases": cases, "open_questions": questions}, indent=2)
