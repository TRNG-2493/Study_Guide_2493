# agents.py - the agents' instructions, plus small helpers (ready-made)
import json
from string import Template

from ai import read_file, write_file

# Agent 1: your Week 8 TestCaseDesigner (instructions + examples)
DESIGNER = read_file("instructions_v1.1.md") + "\n\n" + read_file("examples.txt")
TEMPLATE = Template(read_file("input_template.txt"))

# Agent 2: the new TestPrioritiser
PRIORITISER = read_file("prioritiser.md")


def designer_input(story):
    """Fill the Week 8 template with one story (same code as build_prompts.py)."""
    acs = "\n".join(f"{ac['id']}: {ac['text']}" for ac in story["acceptance_criteria"])
    return TEMPLATE.substitute(story_id=story["story_id"], title=story["title"],
                               max_cases=story["max_cases"], acceptance_criteria=acs)


def save(story_id, step, data):
    """Save one step's checked output as runs/<story>/<step>.json"""
    write_file(f"runs/{story_id}/{step}.json", json.dumps(data, indent=2))


# Lecture 03: the two requirements agents
ANALYST = read_file("analyst.md")
ENHANCER = read_file("enhancer.md")


def numbers_in(text):
    """The numbers in a text, e.g. "$50.00 or 10%" -> {"50.00", "10"}."""
    words = [word.strip('.,:;$%"()[]{}') for word in text.split()]
    return {word for word in words if word and any(ch.isdigit() for ch in word)}


# Lecture 04: the two automation agents
DATA_PLANNER = read_file("data_planner.md")
SCRIPT_WRITER = read_file("script_writer.md")
LOCATORS = json.loads(read_file("locators.json"))


def python_code(reply):
    """The code inside a ```python block of a reply (or the whole reply if there's no block)."""
    if "```python" in reply:
        return reply.split("```python", 1)[1].split("```", 1)[0].strip()
    return reply.strip()


# Lecture 05: the API planning agent (its instructions plus the API specification)
API_PLANNER = read_file("api_planner.md") + "\n\n" + read_file("api_spec.md")


# Lecture 08: the reporting agent
REPORTER = read_file("reporter.md")
