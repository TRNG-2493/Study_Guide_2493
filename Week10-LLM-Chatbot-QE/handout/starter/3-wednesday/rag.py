# rag.py
from faithfulness import words
from llm_app import SYSTEM_PROMPT, read_policy

def load_chunks():
    lines = read_policy().splitlines() + read_policy("help_articles.md").splitlines()
    return {l[:4]: l[5:] for l in lines if l[:2] in ("S-", "H-")}    # id -> text

CHUNKS = load_chunks()

def retrieve(question, k=2):
    """Keyword retriever: rank chunks by shared words with the question (ties: file order)."""
    q = words(question)
    scored = [(len(q & words(text)), cid) for cid, text in CHUNKS.items()]
    ranked = sorted(scored, key=lambda s: -s[0])                      # stable sort keeps file order
    return [cid for score, cid in ranked[:k] if score > 0]

def rag_messages(question, k=2):
    context = "\n".join(f"{cid} {CHUNKS[cid]}" for cid in retrieve(question, k))
    system = SYSTEM_PROMPT.replace("store policy below", "context below") + "\n\nContext:\n" + context
    return [{"role": "system", "content": system}, {"role": "user", "content": question}]
