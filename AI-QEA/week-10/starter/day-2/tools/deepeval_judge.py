"""Provided tool (optional): let DeepEval use call_llm as its judge model.

Without `model=`, DeepEval's LLM metrics (GEval, Faithfulness, AnswerRelevancy...)
call OpenAI and need OPENAI_API_KEY. CallLLMJudge() routes every judge prompt
through the course's call_llm (Claude Code, or Gemini with LLM_PROVIDER=gemini).
Needs: pip install deepeval==4.3.6   (00-setup/week-10.md)
"""
from deepeval.models import DeepEvalBaseLLM

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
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
