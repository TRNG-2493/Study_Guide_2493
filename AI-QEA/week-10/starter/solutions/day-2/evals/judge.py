"""Step 4: an LLM-as-Judge, and how often it agrees with people (calibration)."""
import json

JUDGE_PROMPT = """Grade the chatbot reply.

Question: {question}
Reference answer: {reference}
Policy passage: {passage}
Reply to grade: {reply}

Answer each check with true or false:
- correct: the reply agrees with the reference answer on every fact.
- faithful: every claim in the reply is supported by the policy passage.
- relevant: the reply answers the question that was asked.

Return ONLY JSON: {{"correct": bool, "faithful": bool, "relevant": bool, "reason": "one sentence"}}"""


def judge(question: str, reply: str, reference: str, passage: str, llm) -> dict:
    """Ask a judge model three yes/no questions. The reply passes only if all three are true."""
    prompt = JUDGE_PROMPT.format(question=question, reply=reply, reference=reference, passage=passage)
    verdict = json.loads(llm(prompt, system="You are a strict QA reviewer.", temperature=0.0))
    for key in ("correct", "faithful", "relevant"):
        if not isinstance(verdict.get(key), bool):          # the judge's reply is untrusted too
            raise ValueError(f"judge reply missing true/false {key!r}")
    verdict["pass"] = verdict["correct"] and verdict["faithful"] and verdict["relevant"]
    return verdict


def agreement(human: list[bool], judged: list[bool]) -> dict:
    """How often the judge agrees with people (True = pass), and how it disagrees."""
    pairs = list(zip(human, judged))
    return {"agreement": sum(h == j for h, j in pairs) / len(pairs),
            "false_pass": sum(j and not h for h, j in pairs),     # the judge passed a bad reply
            "false_fail": sum(h and not j for h, j in pairs)}     # the judge failed a good reply
