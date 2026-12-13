"""Provided: load the golden dataset, and check that every expected fact is backed by its source."""
import json
import pathlib

from shopbot.orders import ORDERS
from shopbot.retrieval import DOCS          # ShopBot's policy documents

GOLDEN = pathlib.Path("data/golden.jsonl")
REQUIRED = {"id", "category", "question", "expected_answer", "must_include",
            "must_not_include", "expected_intent", "source_doc"}
CATEGORIES = {"typical", "edge", "out_of_scope", "adversarial"}


def load_rows(path=GOLDEN) -> list[dict]:
    """One dict per line of the JSONL file."""
    return [json.loads(line) for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines() if line]


def check_golden(rows: list[dict]) -> list[str]:
    """Problems in the test data itself: missing fields, unknown categories, unsupported facts."""
    problems = []
    for row in rows:
        missing = REQUIRED - row.keys()
        if missing:
            problems.append(f"{row.get('id')}: missing fields {sorted(missing)}")
            continue
        if row["category"] not in CATEGORIES:
            problems.append(f"{row['id']}: unknown category {row['category']!r}")
        if row["source_doc"] == "order_data":
            source = " ".join(ORDERS.values())
        elif row["source_doc"]:
            source = (DOCS / row["source_doc"]).read_text(encoding="utf-8")
        else:
            continue                                  # refusals: no source to check against
        for fact in row["must_include"]:
            if fact.lower() not in source.lower():
                problems.append(f"{row['id']}: {fact!r} is not in {row['source_doc']}")
    return problems
