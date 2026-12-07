"""Let DeepEval use the course's provider-neutral call_llm() as its judge model.

Without `model=`, DeepEval's LLM metrics (GEval, Faithfulness, Bias, Toxicity...)
call OpenAI and need OPENAI_API_KEY. Passing CallLLMJudge() routes every judge
prompt through call_llm instead, or through a fake in tests.
"""

from deepeval.models import DeepEvalBaseLLM

import shopbot  # noqa: F401  (puts the repo root on sys.path)
from shared.llm import call_llm


class CallLLMJudge(DeepEvalBaseLLM):
    def __init__(self, llm=None):
        self.model = llm or call_llm

    def load_model(self):
        return self.model

    def generate(self, prompt: str, *args, **kwargs) -> str:
        return self.model(prompt)

    async def a_generate(self, prompt: str, *args, **kwargs) -> str:
        return self.generate(prompt)

    def get_model_name(self) -> str:
        return "call_llm judge"
