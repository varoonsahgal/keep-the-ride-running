"""Lab 11: four recorded nights, minute by minute, 18:00 to 20:00."""
import random


def night(kind):
    r = random.Random({"quiet": 3, "busy": 5, "outage": 7, "leak": 11}[kind])
    out, pile = [], 0
    for m in range(120):
        requests = r.randint(5, 10) if kind != "busy" else r.randint(18, 34) if 30 <= m < 90 else r.randint(5, 10)
        rate, p95 = r.uniform(0.92, 1.0), r.uniform(5, 8)
        if kind == "quiet" and (m in (20, 21, 64) or 100 <= m < 109):   # one or two guests at closing time
            requests, rate = 2, 0.5
        if kind == "quiet" and m in (44, 45):           # a two-minute blip that heals itself
            rate = 0.62
        if kind == "busy" and 30 <= m < 90:
            p95 = r.uniform(9, 14)
        if kind == "outage" and m >= 50:
            rate, p95 = r.uniform(0.05, 0.35), r.uniform(14, 22)
        if kind == "leak" and m >= 40 and m % 3 == 0:   # replies look fine, refunds pile up unconfirmed
            pile += 1
        if kind in ("quiet", "busy") and m % 25 == 0:
            pile = 1 - pile
        out.append({"minute": m, "requests": requests, "completion_rate": round(rate, 2), "p95_s": round(p95, 1),
                    "uncertain_open": pile, "cost_cents": round(requests * r.uniform(0.45, 0.6), 1)})
    return out


NIGHTS = {k: night(k) for k in ("quiet", "busy", "outage", "leak")}
TROUBLE = {"outage": 50, "leak": 40}   # the minute it really started
