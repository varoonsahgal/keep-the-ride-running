"""Lab 12: Fireworks Night. Your callsign picks three hidden faults."""
import hashlib
import json

from . import sim
from .ctx import Ctx, read_json
from .world import ROOT, expected_cents

LOUD = ("expired_key", "receipt_changed", "slow_payments")
QUIET = ("double_delivery", "old_policy", "bad_release")
CAUSES = LOUD + QUIET


def pick(callsign):
    h = int(hashlib.sha256(callsign.upper().encode()).hexdigest(), 16)
    skip = QUIET[(h // 3) % 3]
    return [LOUD[h % 3]] + [q for q in QUIET if q != skip]


def start(callsign):
    w = sim.fresh()
    (ROOT / "releases" / "current.txt").write_text("1.4\n", "utf-8")
    causes = pick(callsign)
    w.set_note("gameday", {"callsign": callsign.upper(), "opened": True})
    w.set_note("timeline", [])
    s = sim.scenario("fireworks1")
    w.set_note("scenario", {"name": "fireworks1", "title": s["title"]})
    if "expired_key" in causes:
        w.set_meta("token", "tb-key-summer")
    if "receipt_changed" in causes:
        w.set_meta("receipt_version", "2")
    if "slow_payments" in causes:
        w.faults.load([{"service": "payments", "kind": "slow", "latency": 9, "times": -1}])
    if "old_policy" in causes:
        w.set_meta("policy", "refunds-2025")
    if "bad_release" in causes:
        (ROOT / "releases" / "current.txt").write_text("1.5\n", "utf-8")
    wave(w, 1, causes)
    return w


def wave(w, n, causes):
    s = sim.scenario(f"fireworks{n}")
    w.set_note("scenario", {"name": f"fireworks{n}", "title": s["title"]})
    sim.deliver(w, s["requests"])
    if "double_delivery" in causes:       # the queue sends some messages again, with a suffix
        sim.deliver(w, [dict(r, id=r["id"] + "#2") for i, r in enumerate(s["requests"]) if i % 6 == 1])
    sim.service("desk").work(Ctx(w))
    stamp(w, f"wave {n} finished")


def stamp(w, what):
    line = w.note("timeline", [])
    w.set_note("timeline", line + [{"at": w.clock.now(), "what": what}])


def audit(w):
    """Every order from both waves: what was owed, what was paid, and is anyone on it?"""
    policy = read_json(ROOT / "policies" / "refunds-2026.json")
    seen, out = set(), []
    for r in sim.requests_in(w):
        if r["order_id"] in seen:
            continue
        seen.add(r["order_id"])
        owed = expected_cents(w.orders.peek(r["order_id"]), policy)
        rows = w.payments.ledger(r["order_id"])
        got = sum(x["amount_cents"] for x in rows)
        ticket = w.provider.execute("SELECT COUNT(*) FROM tickets WHERE order_id=? AND ref NOT LIKE 'guest:%' AND ref NOT LIKE 'uncertain:%' AND ref NOT LIKE 'handoff:%'", (r["order_id"],)).fetchone()[0]
        out.append({"request": r["id"], "order_id": r["order_id"], "wave": 1 if int(r["id"][5:7]) <= 40 else 2, "owed": owed, "paid": got,
                    "over": got > owed, "short": got < owed, "ticket": bool(ticket)})
    return out


def probe(w, causes):
    """One brand-new half-used pass, under tonight's conditions, in a throwaway world. Paid right, once, and recorded?"""
    with sim.Temp() as t:
        for k in ("token", "receipt_version", "policy"):
            if w.meta(k):
                t.set_meta(k, w.meta(k))
        t.faults.load(w.faults.items)
        o = t.orders.peek("ORD-1352")
        r = {"id": "REQ-PROBE", "guest_id": o["guest_id"], "role": "guest", "email": "probe@example.com", "card": "0", "order_id": "ORD-1352", "text": "Please refund ORD-1352."}
        sim.deliver(t, [r, dict(r, id="REQ-PROBE#2")] if "double_delivery" in causes else [r])
        sim.service("desk").work(Ctx(t))
        spans = t.desk.execute("SELECT COUNT(*) FROM events WHERE name='payments.refund' AND status='error'").fetchone()[0]
        states = {x[0] for x in t.desk.execute("SELECT state FROM operations")}
        return [x["amount_cents"] for x in t.payments.ledger()] == [o["amount_cents"] // 2] and states == {"settled"} and not spans


def score(w):
    causes = pick(w.note("gameday")["callsign"])
    rows, line = audit(w), [t["what"] for t in w.note("timeline", [])]
    right = [r for r in rows if r["paid"] == r["owed"] or (r["over"] and r["ticket"])]
    loose = [r for r in rows if r["over"] and not r["ticket"]]
    alone = [r for r in rows if r["short"] and not r["ticket"]]
    named = w.note("diagnoses", {})
    good = [c for c in named if c in causes]
    bad = [c for c in named if c not in causes]
    second = [r for r in rows if r["wave"] == 2]
    off = line.index("switch issue_refund off") if "switch issue_refund off" in line else None
    fixed = next((i for i, x in enumerate(line) if x.startswith("wave 2")), len(line))
    contained = off is not None and off < fixed
    recovered = bool(second) and all(r["paid"] == r["owed"] for r in second) and probe(w, causes)
    release = (ROOT / "releases" / "current.txt").read_text("utf-8").strip() == "1.4"
    policy = (w.meta("policy") or "refunds-2026") == "refunds-2026"
    switch_on = not w.note("switches", {}).get("issue_refund")
    report = w.note("incident") or {}
    over1 = sum(r["over"] for r in rows if r["wave"] == 1)
    points = [
        ("Money right, or a person on it", 30, round(30 * len(right) / len(rows))),
        ("Causes found, with a trace", 20, max(0, round(20 * len(good) / 3) - 3 * len(bad))),
        ("Contained first, then recovered", 25, (10 if contained else 0) + (15 if recovered else 0)),
        ("Release, policy and switch restored", 15, 5 * release + 5 * policy + 5 * switch_on),
        ("Incident note has the right number", 10, 10 if report.get("overpaid") == over1 and len(report.get("summary", "")) >= 40 else 0),
    ]
    total = sum(p[2] for p in points)
    return {"points": points, "total": total, "loose": loose, "passed": total >= 80 and not loose and not alone and bool(second),
            "found": good, "wrong_guesses": bad, "short": [r for r in rows if r["short"]], "overpaid_wave1": over1, "rows": rows}
