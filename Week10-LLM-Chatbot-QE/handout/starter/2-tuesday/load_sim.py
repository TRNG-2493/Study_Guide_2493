# load_sim.py
"""Simulated load test (illustrative): users ask, wait for the answer, think, ask again.
The model allows SLOTS calls at once; others queue. Nothing sleeps: time is simulated."""
import heapq, random
from latency import percentile

SLOTS, QUEUE_LIMIT, TIMEOUT, DURATION = 4, 12, 8.0, 60.0

def model_time(rng):
    t = 0.6 + rng.expovariate(1 / 0.6)
    return t + rng.uniform(3, 6) if rng.random() < 0.03 else t

def load_test(users, seed=1):
    rng = random.Random(seed)
    arrivals = [(rng.uniform(0, 2), u) for u in range(users)]      # users start within 2 s
    heapq.heapify(arrivals)
    slot_free, starts, ok, timeouts, rejected = [0.0] * SLOTS, [], [], 0, 0
    while arrivals:
        t, user = heapq.heappop(arrivals)
        if t > DURATION:
            continue
        waiting = sum(1 for s in starts if s > t)
        if waiting >= QUEUE_LIMIT:                                   # like an HTTP 429
            rejected += 1
            heapq.heappush(arrivals, (t + rng.uniform(1, 3), user))
            continue
        slot = min(range(SLOTS), key=slot_free.__getitem__)
        start = max(t, slot_free[slot])
        finish = start + model_time(rng)
        slot_free[slot] = finish
        starts.append(start)
        if finish - t > TIMEOUT:                                     # the user gives up at 8 s
            timeouts += 1
            done = t + TIMEOUT
        else:
            ok.append(finish - t)
            done = finish
        heapq.heappush(arrivals, (done + rng.uniform(1, 3), user))
    total = len(ok) + timeouts + rejected
    return {"users": users, "requests": total, "ok": len(ok), "timeouts": timeouts,
            "rejected": rejected, "error_rate": (timeouts + rejected) / total,
            "p50": percentile(ok, 50), "p95": percentile(ok, 95), "throughput": len(ok) / DURATION}

if __name__ == "__main__":
    print("users  requests  errors (timeout/429)  error rate   p50    p95   answers/s")
    for users in (1, 5, 10, 15, 20, 40):
        r = load_test(users)
        print(f"{r['users']:5}  {r['requests']:8}  {r['timeouts']:7} / {r['rejected']:<9}  {r['error_rate']:9.1%}  "
              f"{r['p50']:5.2f}s {r['p95']:5.2f}s  {r['throughput']:9.2f}")
