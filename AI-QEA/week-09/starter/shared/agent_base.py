"""The Week 8 agent pipeline, shared by every Week 9 agent (provided: you never edit it).

Each agent folder holds instructions.md, prompt_template.txt, input.schema.json
and output.schema.json (W8 D4). An agent module adds two small functions:
render() fills the template, rules() checks what a schema cannot.
"""
import json
import pathlib
from string import Template

from jsonschema import Draft202012Validator

from shared.llm import call_llm

LLM = None  # set to a fake for offline runs (run_chain.py --fake); None = the real model


class AgentOutputError(Exception):
    """The model replied, but the reply broke the output contract."""

    def __init__(self, problems: list[str], raw_reply: str):
        super().__init__("; ".join(problems))
        self.problems = problems
        self.raw_reply = raw_reply


def parse_json_reply(reply: str):
    """W8 D2: tolerate markdown fences, fail loudly on anything else."""
    text = reply.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    try:
        return json.loads(text)
    except json.JSONDecodeError as err:
        raise ValueError(f"Reply is not valid JSON: {err}") from err


def schema_errors(schema: dict, data) -> list[str]:
    """Every JSON Schema violation, as 'path: message' strings."""
    return [
        f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}"
        for e in Draft202012Validator(schema).iter_errors(data)
    ]


def load_spec(folder: pathlib.Path) -> dict:
    return {
        "instructions": (folder / "instructions.md").read_text(),
        "template": Template((folder / "prompt_template.txt").read_text()),
        "input_schema": json.loads((folder / "input.schema.json").read_text()),
        "output_schema": json.loads((folder / "output.schema.json").read_text()),
    }


def run_agent(spec: dict, data: dict, render, rules, llm=None, feedback=None) -> dict:
    """Validate input, render, call, parse, validate output (W8 D5 section 6)."""
    llm = llm or LLM or call_llm

    problems = schema_errors(spec["input_schema"], data)
    if problems:
        raise ValueError(f"Invalid input: {problems}")

    prompt = spec["template"].substitute(
        **render(data),
        input_json=json.dumps(data, indent=2),
        schema=json.dumps(spec["output_schema"], indent=2),
    )
    if feedback:  # W9 D1 section 6: retry with feedback
        prompt += ("\n\nYour previous reply was rejected for these reasons:\n- "
                   + "\n- ".join(feedback)
                   + "\nReturn a corrected reply that fixes every problem.")

    reply = llm(prompt, system=spec["instructions"])

    try:
        output = parse_json_reply(reply)
    except ValueError as err:
        raise AgentOutputError([str(err)], reply) from err
    problems = schema_errors(spec["output_schema"], output)
    if not problems:  # rules assume the structure is valid
        problems = rules(data, output)
    if problems:
        raise AgentOutputError(problems, reply)
    return output


def numbered(items: list[str]) -> str:
    return "\n".join(f"{n}. {text}" for n, text in enumerate(items, start=1))
