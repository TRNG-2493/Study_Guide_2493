# l01_fairness.py
"""Group fairness metrics for the goodwill-return trial, standard library only."""
import csv

def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [{"group": r["age_band"], "y": int(r["deserving"]), "pred": int(r["approved"])}
                for r in csv.DictReader(f)]

def rates(rows):
    tp = sum(r["y"] == 1 and r["pred"] == 1 for r in rows)
    fn = sum(r["y"] == 1 and r["pred"] == 0 for r in rows)
    fp = sum(r["y"] == 0 and r["pred"] == 1 for r in rows)
    tn = sum(r["y"] == 0 and r["pred"] == 0 for r in rows)
    return {"n": len(rows), "selection": (tp + fp) / len(rows),
            "tpr": tp / (tp + fn), "fpr": fp / (fp + tn), "precision": tp / (tp + fp)}

rows = load("goodwill_v1.csv")
print(len(rows), "cases")
groups = sorted({r["group"] for r in rows})
table = {g: rates([r for r in rows if r["group"] == g]) for g in groups}
print(f"{'group':7}{'n':>4}{'selection':>11}{'TPR':>7}{'FPR':>7}{'precision':>11}")
for g, t in table.items():
    print(f"{g:7}{t['n']:>4}{t['selection']:>11.2f}{t['tpr']:>7.2f}{t['fpr']:>7.2f}{t['precision']:>11.2f}")

for metric in ("selection", "tpr", "fpr", "precision"):
    values = [t[metric] for t in table.values()]
    print(f"{metric:10} difference {max(values) - min(values):.2f}  ratio {min(values) / max(values):.2f}")
