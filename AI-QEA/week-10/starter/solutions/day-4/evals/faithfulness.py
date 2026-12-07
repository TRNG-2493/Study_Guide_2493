"""Step 4: faithfulness, claim by claim. Is every claim in the reply supported by the retrieved context?

The reply is split into claims (here: sentences). A judge model decides, for each
claim, whether the context supports it. The score is the share of supported claims.
"""
import json
import re

FAITHFULNESS_SYSTEM = "You check whether claims are supported by a context. You never use outside knowledge."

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
    """The share of the reply's claims that the context supports, and the unsupported ones."""
    claims = split_claims(reply)
    if not claims:
        return {"score": None, "unsupported": []}
    raw = llm(FAITHFULNESS_PROMPT.format(context="\n".join(context),
                                         claims="\n".join(f"- {c}" for c in claims)),
              system=FAITHFULNESS_SYSTEM, temperature=0.0)
    verdicts = json.loads(raw)["verdicts"]                 # untrusted model output
    if len(verdicts) != len(claims) or not all(isinstance(v.get("supported"), bool) for v in verdicts):
        raise ValueError("faithfulness judge: one true/false verdict per claim expected")
    unsupported = [c for c, v in zip(claims, verdicts) if not v["supported"]]
    return {"score": 1 - len(unsupported) / len(claims), "unsupported": unsupported}
