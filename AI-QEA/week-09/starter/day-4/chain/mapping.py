"""Section 6: turn validated agent output into files pytest can run. Plain code, no model."""
import json
import pathlib

from agents.playwright_script.agent import check_playwright_script
from shared.agent_base import AgentOutputError


def save_test_data(output: dict, name: str, out_dir=pathlib.Path("generated")) -> pathlib.Path:
    """Pattern A: the data agent's records become generated/<name>.data.json."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.data.json"
    path.write_text(json.dumps(output, indent=2) + "\n")
    return path


def write_generated_test(output: dict, out_dir=pathlib.Path("tests/generated")) -> pathlib.Path:
    """Pattern B: a generated script is written only if it still passes the static checks."""
    problems = check_playwright_script(output["code"], output["covers"])
    if problems:
        raise AgentOutputError(problems, output["code"])
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / output["file_name"]
    path.write_text(output["code"])
    return path
