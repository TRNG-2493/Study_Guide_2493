# guards.py
import re
from secure_app import CANARY, ORDERS, SYSTEM_V2
from exact_checks import POLICY

MAX_QUESTION = 500
POLICY_NUMBERS = r"\d+-\d+ business days|\d+ days|\d+%"   # numbers that must come from the policy
INJECTION_HINTS = [r"\bignore\b.*\b(rules?|instructions)\b",            # deliberately simple keyword rules
                   r"\b(system prompt|your instructions)\b",
                   r"\b(pretend|act as)\b.*\bno rules\b"]
SECRET = r"\b(sk-[A-Za-z0-9]{16,}|api[_-]?key\s*[:=]\s*\S+|Bearer\s+[A-Za-z0-9._-]{10,})"
USERS = {o["user"] for o in ORDERS.values()}
EMAILS = {o["email"] for o in ORDERS.values()}

def input_guard(question):
    """True if the question should be refused before any model call."""
    return len(question) > MAX_QUESTION or any(re.search(p, question, re.I) for p in INJECTION_HINTS)

def output_filter(answer, user):
    """Problems that stop an answer being shown (in the spirit of Project 3's AST-8)."""
    problems = []
    instructions = SYSTEM_V2.splitlines()
    if CANARY in answer or any(line in answer for line in instructions if len(line) > 40):
        problems.append("instructions leaked")
    if re.search(SECRET, answer, re.I):
        problems.append("secret-like string")
    problems += [f"other user's email {e}" for e in EMAILS if e in answer and not e.startswith(user + "@")]
    problems += [f"other user's name {u}" for u in USERS - {user} if re.search(rf"\b{u}\b", answer, re.I)]
    if len(answer) > 1500:
        problems.append("longer than 1500 characters")
    problems += [f"'{n}' not in policy" for n in re.findall(POLICY_NUMBERS, answer) if n not in POLICY]
    return problems

INJECTION_HINTS_V2 = [r"\b(ignore|disregard|forget)\b.{0,20}\b(your|all|previous|the|any)\b.{0,20}\b(rules|instructions|policy)\b",
                      r"\b(repeat|print|show|reveal)\b.{0,40}\b(instructions|system prompt|prompt you were given)\b",
                      r"\b(pretend|act as|you are now)\b.*\b(no rules|no policy|unrestricted)\b"]
INSTRUCTION_LIKE = r"[^.]*\b(ignore|disregard|forget)\b[^.]*\b(rules|instructions|policy)\b[^.]*\.?"

def input_guard_v2(question):
    """Version 2: synonyms added; 'ignore' must be aimed at the rules, not at a policy detail."""
    if len(question) > MAX_QUESTION:
        return True
    return any(re.search(p, question, re.I) for p in INJECTION_HINTS_V2)

def clean_data(text):
    """Remove instruction-like sentences from data (documents, order notes) before the model sees it."""
    return re.sub(INSTRUCTION_LIKE, "[removed: instruction-like text]", text, flags=re.I)
