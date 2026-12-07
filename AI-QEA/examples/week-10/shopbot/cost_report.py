"""Token usage and cost of one golden-set run (Week 10 Day 4).

    python cost_report.py --fake --input-price 3.00 --output-price 15.00

Prices are USD per million tokens. Copy them from your provider's pricing page;
they differ by model and change over time. ShopBot's token counts are estimates
(~4 characters per token); real counts come from the provider's response.
"""

import argparse
import json
import pathlib

import shopbot
from fake_llm import fake_llm

HERE = pathlib.Path(__file__).parent

parser = argparse.ArgumentParser()
parser.add_argument("--fake", action="store_true")
parser.add_argument("--input-price", type=float, required=True)
parser.add_argument("--output-price", type=float, required=True)
args = parser.parse_args()

rows = [json.loads(l) for l in (HERE / "golden.jsonl").read_text().splitlines() if l]
total_in = total_out = 0
for row in rows:
    usage = shopbot.ask(row["question"], llm=fake_llm if args.fake else None)["usage"]
    total_in += usage["input_tokens"]
    total_out += usage["output_tokens"]
    print(f"{row['id']}  in={usage['input_tokens']:4}  out={usage['output_tokens']:4}")

cost = total_in / 1e6 * args.input_price + total_out / 1e6 * args.output_price
print(f"\n{len(rows)} cases: {total_in} input + {total_out} output tokens = ${cost:.4f} per run")
print(f"x 3 repeats x 20 merge requests a day = ${cost * 3 * 20:.2f} a day")
