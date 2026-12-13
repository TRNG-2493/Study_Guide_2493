# l12_load.py
from load_sim import load_test

SLO_P95, MAX_ERROR_RATE = 6.0, 0.01

results = [load_test(users) for users in (1, 5, 10, 15, 20, 40)]
print("users  requests  timeouts  rejected  error rate    p95  answers/s")
for r in results:
    print(f"{r['users']:5}  {r['requests']:8}  {r['timeouts']:8}  {r['rejected']:8}  "
          f"{r['error_rate']:10.1%}  {r['p95']:5.2f}s  {r['throughput']:9.2f}")

def meets_slo(r):
    return r["p95"] <= SLO_P95 and r["error_rate"] <= MAX_ERROR_RATE

first_bad = next(r for r in results if not meets_slo(r))
capacity = max(r["users"] for r in results if r["users"] < first_bad["users"])
print(f"Meets the SLO (p95 <= {SLO_P95:.0f}s, errors <= {MAX_ERROR_RATE:.0%}) up to {capacity} users; "
      f"fails from {first_bad['users']}")
print(f"Throughput ceiling: about {max(r['throughput'] for r in results):.1f} answers/s")
