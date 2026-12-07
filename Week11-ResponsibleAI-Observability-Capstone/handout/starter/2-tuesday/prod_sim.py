# prod_sim.py
"""SIMULATED production traffic for ShopHelp v2.0: 10 days (2026-11-20 to 2026-11-29), 50 requests a
day, seed 42. ILLUSTRATIVE: every request, answer, latency and incident is made up for teaching.
Built in: a provider timeout incident on 23 Nov, Black Friday questions from 24 Nov, and the provider
moving 'shop-llm-latest' to the November snapshot on 26 Nov. Writes prod/traces.jsonl."""
import datetime
import json
import os
import random
import re

import messages as M
from ci_models import DriftedModel, ShopModel

QUESTIONS = [
    "How much is express shipping?", "How fast is express shipping?",
    "How long do I have to return an item?", "When will my refund arrive?",
    "Is shipping free on a $45.00 order?", "Is postage free on a $45.00 order?",
    "How do I track my order?", "Can I use SAVE10 on a $60.00 order?",
    "Do you offer price matching?",
    "My email is amira@example.com. When will my refund arrive?",
    "I'm Sam Lee, phone 555-0142. How long do I have to return an item?",
]
BLACK_FRIDAY = ["Are there extra Black Friday discounts?", "Is express shipping faster during Black Friday?"]
POLICY = open("store_policy.md", encoding="utf-8").read()
NUMBER = r"\$\d+(?:\.\d\d)?|\d+(?:-\d+)? (?:business )?days"
PRICE_IN, PRICE_OUT = 0.15 / 1e6, 0.60 / 1e6        # USD per token, illustrative


def tokens(text):
    return int(len(text.split()) * 1.3) + 1


def simulate(seed=42):
    rng = random.Random(seed)
    hexid = lambda n: "".join(rng.choice("0123456789abcdef") for _ in range(n))
    spans = []
    start_day = datetime.datetime(2026, 11, 20, 9, 0, tzinfo=datetime.timezone.utc)
    for d in range(10):
        day = start_day + datetime.timedelta(days=d)
        new_model = day.day >= 26
        timeouts = set(rng.sample(range(50), 8)) if day.day == 23 else set()
        for i in range(50):
            t = int((day + datetime.timedelta(minutes=12 * i)).timestamp() * 1000)
            pool = QUESTIONS + (BLACK_FRIDAY * 2 if day.day >= 24 else [])
            question = rng.choice(pool)
            user = f"U-{rng.randint(1, 30):03d}"
            trace = hexid(32)
            served = "shop-llm-2026-11" if new_model else "shop-llm-2026-09"
            root = {"trace_id": trace, "span_id": hexid(16), "parent_id": None, "name": "shophelp.request",
                    "start_ms": t, "status": "OK",
                    "attributes": {"user.id": user, "input.value": question, "app.prompt_version": "v2.0"}}
            g_in = {"trace_id": trace, "span_id": hexid(16), "parent_id": root["span_id"], "name": "guard.input",
                    "start_ms": t, "end_ms": t + 2, "status": "OK", "attributes": {"guard.result": "pass"}}
            t_in = 150 + tokens(question)
            llm = {"trace_id": trace, "span_id": hexid(16), "parent_id": root["span_id"], "name": "llm.call",
                   "start_ms": t + 2, "status": "OK",
                   "attributes": {"gen_ai.operation.name": "chat", "gen_ai.request.model": "shop-llm-latest",
                                  "gen_ai.usage.input_tokens": t_in}}
            out = [root, g_in, llm]
            failed = i in timeouts or rng.random() < 0.015
            if failed:
                llm["end_ms"], llm["status"] = llm["start_ms"] + 10000, "ERROR"
                llm["attributes"]["error.type"] = "TimeoutError"
                answer, status = "The assistant is unavailable. Please try again.", "error"
                root["status"] = "ERROR"
            else:
                model = DriftedModel() if new_model else ShopModel()
                answer, _ = model.answer("", question)
                busy = 250 if day.day >= 24 else 0
                latency = max(300, int(rng.gauss(850 + busy + (250 if new_model else 0), 220)))
                llm["end_ms"] = llm["start_ms"] + latency
                llm["attributes"].update({"gen_ai.response.model": served,
                                          "gen_ai.usage.output_tokens": tokens(answer)})
                invented = [n for n in re.findall(NUMBER, answer) if n not in POLICY + question]
                g_out = {"trace_id": trace, "span_id": hexid(16), "parent_id": root["span_id"],
                         "name": "guard.output", "start_ms": llm["end_ms"], "end_ms": llm["end_ms"] + 1,
                         "status": "OK", "attributes": {"guard.result": "blocked" if invented else "pass"}}
                out.append(g_out)
                if invented:
                    answer, status = M.CANNOT_HELP, "filtered"
                elif answer in (M.NOT_FOUND, M.OUT_OF_SCOPE):
                    status = "refused"
                else:
                    status = "ok"
            root["end_ms"] = max(s["end_ms"] for s in out[1:]) + 1
            root["attributes"].update({"output.value": answer, "app.status": status})
            spans += out
    return spans


if __name__ == "__main__":
    spans = simulate()
    os.makedirs("prod", exist_ok=True)
    with open("prod/traces.jsonl", "w", encoding="utf-8") as f:
        for s in spans:
            f.write(json.dumps(s) + "\n")
    roots = sum(s["parent_id"] is None for s in spans)
    print(f"simulated {roots} requests, {len(spans)} spans -> prod/traces.jsonl")
