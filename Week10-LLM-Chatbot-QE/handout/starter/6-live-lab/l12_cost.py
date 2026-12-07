# l12_cost.py
import json
from chat_model import ChatModel
from chat_service import ChatService
from llm_app import ScriptedModel, build_messages
from tokens import estimate_tokens, message_tokens

PRICE_PER_MILLION = {"input": 1.00, "output": 4.00}

def call_cost(tokens_in, tokens_out):
    return (tokens_in * PRICE_PER_MILLION["input"] + tokens_out * PRICE_PER_MILLION["output"]) / 1_000_000

model = ScriptedModel("replies/v1.json")
total_in = total_out = 0
golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
for g in golden:
    messages = build_messages(g["question"])
    total_in += message_tokens(messages)
    total_out += estimate_tokens(model.complete(messages))
cost = call_cost(total_in, total_out)
print(f"Golden run: {total_in} tokens in, {total_out} out, ${cost:.4f} (${cost / len(golden):.6f} per question)")
print(f"Share of cost from input: {total_in * PRICE_PER_MILLION['input'] / 1_000_000 / cost:.0%}")

QUESTIONS = ["How much is shipping on a $45 order?", "What about express?", "How long is standard delivery?",
             "Can I use SAVE10 on $55?", "How long do I have to return things?", "Can I return a gift card?"]

def conversation_tokens(turns, window):
    service, cid, tokens_in = ChatService(ChatModel(), window=window), None, 0
    for i in range(turns):
        cid = service.chat("amira", QUESTIONS[i % len(QUESTIONS)], cid)["conversation_id"]
        tokens_in += message_tokens(service.last_messages)
    return tokens_in

for turns in (4, 12, 30):
    full, windowed = conversation_tokens(turns, 1000), conversation_tokens(turns, 6)
    print(f"{turns:2} turns: all history {full:6} tokens in, last 6 turns {windowed:6}, ratio {full / windowed:.2f}")

BUDGET = 0.0005
per_question = cost / len(golden)
print(f"Budget per question ${BUDGET}: {'PASS' if per_question <= BUDGET else 'FAIL'}")
