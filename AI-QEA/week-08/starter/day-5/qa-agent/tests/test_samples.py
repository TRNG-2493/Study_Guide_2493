"""W8 D4 section 7: every known-good sample output must pass the contract and the rules."""
import json
import pathlib

from jsonschema import Draft202012Validator

from agents.test_case_designer.validation import business_rules

AGENT = pathlib.Path("agents/test_case_designer")
OUTPUT_SCHEMA = json.loads((AGENT / "output.schema.json").read_text())


def test_sample_outputs_match_contract():
    for sample in (AGENT / "samples").glob("*.output.json"):
        data = json.loads(sample.read_text())
        errors = list(Draft202012Validator(OUTPUT_SCHEMA).iter_errors(data))
        assert not errors, f"{sample.name}: {[e.message for e in errors]}"


def test_sample_outputs_follow_business_rules():
    for sample in (AGENT / "samples").glob("*.output.json"):
        source = sample.with_name(sample.name.replace(".output.", ".input."))
        criteria = json.loads(source.read_text())["criteria"]
        assert business_rules(json.loads(sample.read_text()), criteria) == [], sample.name
