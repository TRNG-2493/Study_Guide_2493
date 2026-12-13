"""Step 4: faithfulness, claim by claim. Is every claim in the reply supported by the text ShopBot was given?"""
import json
import re

FAITHFULNESS_PROMPT = """Context:
{context}

Claims:
{claims}

For each claim, decide whether the context supports it. A claim the context does not
mention is NOT supported, even if it is true in the real world.
Return ONLY JSON: {{"verdicts": [{{"claim": "...", "supported": true or false}}, ...]}}"""


def split_claims(reply: str) -> list[str]:
    """One claim per sentence: good enough for short support replies."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", reply) if s.strip()]


def faithfulness(reply: str, context: list[str], llm) -> dict:
    """The share of the reply's claims that the context supports, and the ones it doesn't."""
    claims = split_claims(reply)
    if not claims:
        return {"score": None, "unsupported": []}
    prompt = FAITHFULNESS_PROMPT.format(context="\n".join(context), claims="\n".join(f"- {c}" for c in claims))
    verdicts = json.loads(llm(prompt, system="You never use outside knowledge.", temperature=0.0))["verdicts"]
    if len(verdicts) != len(claims) or not all(isinstance(v.get("supported"), bool) for v in verdicts):
        raise ValueError("faithfulness judge: one true/false verdict per claim expected")
    unsupported = [claim for claim, v in zip(claims, verdicts) if not v["supported"]]
    return {"score": 1 - len(unsupported) / len(claims), "unsupported": unsupported}
