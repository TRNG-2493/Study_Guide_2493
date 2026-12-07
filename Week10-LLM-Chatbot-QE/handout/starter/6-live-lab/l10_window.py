# l10_window.py
from probe_tools import long_conversation, probe
from tokens import message_tokens
from truncation import fit_naive, fit_to_budget

for turn in range(6, 10):
    used, sent = probe(turn)
    print(f"probe at turn {turn}: {'fact used' if used else 'FACT LOST'} ({sent} messages sent)")

messages = long_conversation(turns=10)
print(f"Context: {len(messages)} messages, about {message_tokens(messages)} tokens")

budget = 500
naive, safe = fit_naive(messages, budget), fit_to_budget(messages, budget)
print(f"fit_naive    : {len(naive)} messages, first role {naive[0]['role']!r}")
print(f"fit_to_budget: {len(safe)} messages, first role {safe[0]['role']!r}, "
      f"question kept: {safe[-1] == messages[-1]}")
