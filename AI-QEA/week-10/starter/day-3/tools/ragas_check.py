"""Provided tool (optional): cross-check your document metrics with Ragas.

    pip install ragas==0.4.4           (00-setup/week-10.md)
    python tools/ragas_check.py

Ragas' ID-based metrics need no model. They should give the same numbers as
evals/retrieval_metrics.py (doc_recall, doc_precision).
"""
import asyncio
import pathlib
import sys
import warnings

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))   # the day folder
import starter_path  # noqa: E402,F401  (finds ../shopbot and ../shared)
warnings.filterwarnings("ignore")

from ragas import SingleTurnSample                                       # noqa: E402
from ragas.metrics import IDBasedContextPrecision, IDBasedContextRecall  # noqa: E402

from evals.golden import load_rows                                       # noqa: E402
from shopbot.retrieval import retrieve                                   # noqa: E402

for row in load_rows():
    if not (row["source_doc"] or "").endswith(".md"):
        continue
    sample = SingleTurnSample(retrieved_context_ids=[p["source"] for p in retrieve(row["question"])],
                              reference_context_ids=[row["source_doc"]])
    recall = asyncio.run(IDBasedContextRecall().single_turn_ascore(sample))
    precision = asyncio.run(IDBasedContextPrecision().single_turn_ascore(sample))
    print(f"{row['id']}  Ragas doc_recall={recall:.1f}  doc_precision={precision:.1f}")
