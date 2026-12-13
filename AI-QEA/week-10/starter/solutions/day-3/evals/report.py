"""Provided: run the RAG evaluation over the golden set, and write a report people can act on."""
import json
import pathlib
from datetime import date

from evals.faithfulness import faithfulness
from evals.retrieval_metrics import retrieval_scores
from shopbot.retrieval import retrieve


def evaluate(rows: list[dict], ask, judge_llm) -> list[dict]:
    """Retrieval and generation scores side by side, for every row answered from a policy document."""
    results = []
    for row in rows:
        if not (row["source_doc"] or "").endswith(".md"):
            continue                                          # order data and refusals: no document
        reply = ask(row["question"])["reply"]
        context = [p["text"] for p in retrieve(row["question"])]
        results.append({"id": row["id"], "category": row["category"], "expected_doc": row["source_doc"],
                        **retrieval_scores(row),
                        "faithfulness": faithfulness(reply, context, judge_llm)["score"],
                        "reply": reply})
    return results


def write_report(results: list[dict], model: str, out_dir=pathlib.Path("reports")) -> str:
    """reports/rag_eval.json for machines, reports/rag_eval.md for people. Returns the Markdown."""
    out_dir.mkdir(exist_ok=True)
    (out_dir / "rag_eval.json").write_text(json.dumps({"model": model, "rows": results}, indent=2) + "\n")
    fmt = lambda x: "-" if x is None else f"{x:.2f}"            # noqa: E731
    lines = [f"# RAG evaluation: {date.today()}, model: {model}, {len(results)} rows", "",
             "| Row | Category | Expected doc | Retrieved | Doc recall | Fact recall | Faithfulness |",
             "|---|---|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['id']} | {r['category']} | {r['expected_doc']} | {', '.join(r['retrieved'])} "
                     f"| {fmt(r['doc_recall'])} | {fmt(r['fact_recall'])} | {fmt(r['faithfulness'])} |")
    problems = [r["id"] for r in results
                if r["doc_recall"] < 1 or (r["fact_recall"] is not None and r["fact_recall"] < 1)]
    lines += ["", f"**Retrieval problems:** {', '.join(problems) or 'none'}"]
    markdown = "\n".join(lines) + "\n"
    (out_dir / "rag_eval.md").write_text(markdown, encoding="utf-8")
    return markdown
