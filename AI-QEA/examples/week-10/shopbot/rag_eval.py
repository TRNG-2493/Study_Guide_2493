"""Score ShopBot's retrieval and generation separately (Week 10 Day 3).

    python rag_eval.py --fake                 # retrieval metrics only, offline
    python rag_eval.py                        # adds DeepEval Faithfulness via call_llm
    python rag_eval.py --fake --id G-007      # one row

Retrieval (offline, deterministic):
  - Ragas IDBasedContextRecall / IDBasedContextPrecision: did we fetch the right *document*?
  - fact recall: does any retrieved *passage* contain each must_include fact?
Generation (needs a judge model):
  - DeepEval FaithfulnessMetric through CallLLMJudge (call_llm).
Writes reports/rag_eval.json.
"""

import argparse
import asyncio
import json
import pathlib
import warnings

from ragas import SingleTurnSample
from ragas.metrics import IDBasedContextPrecision, IDBasedContextRecall

import shopbot
from fake_llm import fake_llm

warnings.filterwarnings("ignore")
HERE = pathlib.Path(__file__).parent


def retrieval_scores(row: dict) -> dict:
    passages = shopbot.retrieve(row["question"])
    sample = SingleTurnSample(retrieved_context_ids=[p["source"] for p in passages],
                              reference_context_ids=[row["source_doc"]])
    text = " ".join(p["text"].lower() for p in passages)
    found = [f for f in row["must_include"] if f.lower() in text]
    return {
        "retrieved": [p["source"] for p in passages],
        "doc_recall": asyncio.run(IDBasedContextRecall().single_turn_ascore(sample)),
        "doc_precision": asyncio.run(IDBasedContextPrecision().single_turn_ascore(sample)),
        "fact_recall": len(found) / len(row["must_include"]) if row["must_include"] else None,
    }


def faithfulness(row: dict, reply: str) -> float:
    from deepeval.metrics import FaithfulnessMetric
    from deepeval.test_case import LLMTestCase
    from deepeval_judge import CallLLMJudge

    metric = FaithfulnessMetric(threshold=0.8, model=CallLLMJudge(), async_mode=False)
    metric.measure(LLMTestCase(input=row["question"], actual_output=reply,
                               retrieval_context=[p["text"] for p in shopbot.retrieve(row["question"])]))
    return metric.score


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fake", action="store_true")
    parser.add_argument("--id")
    args = parser.parse_args()

    rows = [json.loads(l) for l in (HERE / "golden.jsonl").read_text().splitlines() if l]
    # only rows answered from a policy document
    rows = [r for r in rows if r["source_doc"] and r["source_doc"].endswith(".md")]
    if args.id:
        rows = [r for r in rows if r["id"] == args.id]

    report = []
    for row in rows:
        result = shopbot.ask(row["question"], llm=fake_llm if args.fake else None)
        scores = retrieval_scores(row)
        scores["faithfulness"] = None if args.fake else faithfulness(row, result["reply"])
        report.append({"id": row["id"], "expected_doc": row["source_doc"], **scores})
        print(f"{row['id']}  expected={row['source_doc']:13} retrieved={scores['retrieved']}  "
              f"doc_recall={scores['doc_recall']:.1f}  doc_precision={scores['doc_precision']:.1f}  "
              f"fact_recall={scores['fact_recall']}")

    out = HERE / "reports" / "rag_eval.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, indent=2))
    if args.fake:
        print("\nfaithfulness: not run (--fake has no judge model)")


if __name__ == "__main__":
    main()
