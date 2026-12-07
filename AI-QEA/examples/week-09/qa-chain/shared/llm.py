"""Re-export call_llm() from the repository's shared/llm.py.

The real call_llm (Claude Code by default) lives in <repo root>/shared/llm.py.
This file only makes `from shared.llm import call_llm` work when you run
commands from this example folder.
"""

import importlib.util
import pathlib

_REPO_LLM = pathlib.Path(__file__).resolve().parents[4] / "shared" / "llm.py"
_spec = importlib.util.spec_from_file_location("repo_shared_llm", _REPO_LLM)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)

call_llm = _module.call_llm
LLMError = _module.LLMError
