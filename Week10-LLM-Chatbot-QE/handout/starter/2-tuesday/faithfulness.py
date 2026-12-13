# faithfulness.py
import json, re
from semantic import normalise, STOP
from llm_app import ScriptedModel, build_messages, read_policy

RULES = [line for line in read_policy().splitlines() if line.startswith("S-")]
QUESTION_WORDS = {"how", "long", "much", "what", "when", "do", "have", "will", "get", "if"}
EXTRA_STOP = {"yes", "no", "not", "so", "that", "only", "also", "our", "their", "must"}

def words(text):
    tokens = re.findall(r"\$?\d+(?:\.\d\d)?(?:-\d+)?%?|[a-z]+", normalise(text))
    return {t.rstrip("s") for t in tokens if t not in STOP and t not in EXTRA_STOP}

def claims(answer):
    return [c for c in re.split(r"(?<=[.!?])\s+", answer.strip()) if words(c)]

def supported(claim, question):
    w = words(claim) - words(question)                     # words the question already gave don't count
    best = max(len(w & words(rule)) / len(w) for rule in RULES) if w else 1.0
    numbers = re.findall(r"\d+(?:\.\d\d)?(?:-\d+)?", claim)
    numbers_ok = all(any(n in rule for rule in RULES) or n in question for n in numbers)
    return best >= 0.5 and numbers_ok

def faithfulness(answer, question):
    cs = claims(answer)
    return sum(supported(c, question) for c in cs) / len(cs), cs

def relevance(answer, question):
    q = words(question) - QUESTION_WORDS
    return len(q & words(answer)) / len(q) if q else 1.0

if __name__ == "__main__":
    model = ScriptedModel("replies/v1.json")
    for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
        g = json.loads(line)
        if not g["should_refuse"]:
            answer = json.loads(model.complete(build_messages(g["question"])))["answer"]
            score, cs = faithfulness(answer, g["question"])
            print(f"{g['id']}  claims {len(cs)}  faithfulness {score:.2f}  "
                  f"word-overlap relevance {relevance(answer, g['question']):.2f}")
    q, off_topic = "How long do I have to return an item?", "Standard delivery takes 3-5 business days."
    print("off-topic reply: faithfulness %.2f, word-overlap relevance %.2f"
          % (faithfulness(off_topic, q)[0], relevance(off_topic, q)))
