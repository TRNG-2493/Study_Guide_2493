"""The test case designer agent: validate input, render, call the model, parse, validate output."""
import json
import pathlib
from string import Template

from shared.llm import call_llm
from agents.test_case_designer.validation import (
    business_rules, parse_json_reply, schema_errors)

HERE = pathlib.Path(__file__).parent
INSTRUCTIONS = (HERE / "instructions.md").read_text()
TEMPLATE = Template((HERE / "prompt_template.txt").read_text())
INPUT_SCHEMA = json.loads((HERE / "input.schema.json").read_text())
OUTPUT_SCHEMA = json.loads((HERE / "output.schema.json").read_text())


class AgentOutputError(Exception):
    """The model replied, but the reply broke the output contract."""

    def __init__(self, problems: list[str], raw_reply: str):
        super().__init__("; ".join(problems))
        self.problems = problems
        self.raw_reply = raw_reply


def run(story_input: dict, llm=None) -> dict:
    llm = llm or call_llm  # tests pass a fake; production uses the real model

    # 1. Validate input against the input contract
    problems = schema_errors(INPUT_SCHEMA, story_input)
    if problems:
        raise ValueError(f"Invalid input: {problems}")

    # 2. Render the prompt template
    criteria = story_input["criteria"]
    prompt = TEMPLATE.substitute(
        story=story_input["story"],
        criteria="\n".join(f"{n}. {c}" for n, c in enumerate(criteria, start=1)),
        schema=json.dumps(OUTPUT_SCHEMA, indent=2),
    )

    # 3. Call the model with the agent's instructions
    reply = llm(prompt, system=INSTRUCTIONS)

    # 4. Parse, then 5. validate structure, then business rules
    try:
        output = parse_json_reply(reply)
    except ValueError as err:
        raise AgentOutputError([str(err)], reply) from err
    problems = schema_errors(OUTPUT_SCHEMA, output)
    if not problems:  # business rules assume the structure is valid
        problems = business_rules(output, criteria)
    if problems:
        raise AgentOutputError(problems, reply)
    return output
