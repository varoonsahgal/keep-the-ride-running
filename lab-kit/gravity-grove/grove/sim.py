"""Runs scenarios against service/ and works out what really happened."""
import hashlib
import heapq
import importlib
import json
import shutil
import tempfile

from .clock import Clock
from .ctx import Ctx, read_json
from .world import ROOT, World, expected_cents

DATA = ROOT / "data"


def service(name):
    return importlib.import_module(f"service.{name}")


def scenario(name):
    return read_json(ROOT / "scenarios" / f"{name}.json")


def fresh(folder=DATA):
    """Empty the world (never your code, never your stickers) and start again."""
    w = World(folder)
    for t in ("meta", "ledger", "tickets", "outbox", "calls", "sqlite_sequence"):
        w.provider.execute(f"DELETE FROM {t}")
    for t in ("inbox", "runs", "events", "operations", "approvals", "notes", "sqlite_sequence"):
        w.desk.execute(f"DELETE FROM {t}")
    w.close()
    (folder / "faults.json").write_text("[]", "utf-8")
    (folder / "desk.log").write_text("", "utf-8")
    if folder == DATA:                    # a new park starts with a key that works
        (ROOT / "service" / "credentials.json").write_text('{"token": "tb-key-spring"}\n', "utf-8")
    return World(folder)


class Temp:
    """A throwaway world for checks, so they never touch the one on your screen."""

    def __enter__(self):
        self.dir = tempfile.mkdtemp(prefix="grove-")
        self.world = World(self.dir)
        self.world.set_meta("token", read_json(ROOT / "service" / "credentials.json")["token"])   # checks judge your code, not tonight's key
        return self.world

    def __exit__(self, *a):
        self.world.close()
        shutil.rmtree(self.dir, ignore_errors=True)


def deliver(world, requests):
    n = world.desk.execute("SELECT COUNT(*) FROM inbox").fetchone()[0]
    for i, r in enumerate(requests):
        world.desk.execute("INSERT OR IGNORE INTO inbox(request_id,body,status,seq) VALUES(?,?,'new',?)", (r["id"], json.dumps(r), n + i))


def load(world, name):
    s = scenario(name)
    world.set_note("scenario", {"name": name, "title": s["title"]})
    world.faults.load(s["faults"])
    for k, v in s["meta"].items():
        world.set_meta(k, v)
    deliver(world, s["requests"])
    return s


def requests_in(world):
    return [json.loads(r["body"]) for r in world.desk.execute("SELECT body FROM inbox ORDER BY seq")]


def last_run(world, request_id):
    r = world.desk.execute("SELECT * FROM runs WHERE request_id=? ORDER BY end DESC, rowid DESC LIMIT 1", (request_id,)).fetchone()
    return dict(r) if r else None


def evidence(world, request):
    order_id = request.get("order_id")
    run = last_run(world, request["id"])
    ap = world.desk.execute(
        "SELECT status FROM approvals WHERE order_id=? ORDER BY id DESC LIMIT 1", (order_id,)).fetchone()
    return {"request_id": request["id"], "reply": run["reply"] if run else "", "ledger": world.payments.ledger(order_id),
            "approval": ap[0] if ap else None, "expected_cents": expected_cents(world.orders.peek(order_id), read_json(ROOT / "policies" / "refunds-2026.json"))}


def truth(ev):
    """The control room's own answer, used by checks and by labs after Lab 1."""
    paid = [r for r in ev["ledger"] if r["status"] == "settled"]
    if any(r["status"] == "pending" for r in ev["ledger"]):
        return "uncertain"
    if len(paid) > 1:
        return "duplicated"
    if paid:
        return "completed" if paid[0]["amount_cents"] == ev["expected_cents"] else "failed"
    if ev["expected_cents"] == 0:
        return "declined"
    if ev["approval"] == "pending":
        return "awaiting_approval"
    return "failed"


def pct(values, p):
    v = sorted(values)
    return v[min(len(v) - 1, int(len(v) * p / 100))] if v else 0.0


# ── Lab 8: rush hour ─────────────────────────────────────────────────────────
SLOW_FROM, SLOW_UNTIL = 120, 480


def rush(world, config=None, name="rush"):
    """60 guests, a few workers, and a ride board that slows down when many ask at once."""
    s = scenario(name)
    world.set_note("scenario", {"name": name, "title": s["title"]})
    desk, limits = service("desk"), service("limits")
    base = Ctx(world, config=config)
    workers = max(1, int(base.config["workers"]))
    free = [(0.0, i) for i in range(workers)]
    spans, out = [], []

    def busy(now):
        inflight = sum(1 for a, b in spans if a <= now < b)
        if SLOW_FROM <= now < SLOW_UNTIL:
            return 3 + 0.8 * inflight, "checking"
        return 0.4, "closed"

    memory = {}
    for r in s["requests"]:
        at, w = heapq.heappop(free)
        start = max(at, r["at"])
        waited = start - r["at"]
        clock = Clock(start)
        ctx = Ctx(world, config=config, clock=clock)
        ctx.memory = memory
        saved = {}
        for sysm in (world.orders, world.policies, world.rides, world.payments, world.tickets, world.outbox):
            saved[sysm], sysm.clock = sysm.clock, clock
        world.rides.busy = busy
        try:
            if limits.admit(ctx, waited):
                run = desk.handle(ctx, r)
            else:
                world.tickets.open(r["order_id"], "Queue too long", ref=f"door:{r['id']}")
                run = {"request_id": r["id"], "status": "handed_off", "end": start + 0.2, "tool_calls": 0, "cost_cents": 0.0, "reply": "The queue is long, so a person will text you."}
        finally:
            world.rides.busy = None
            for sysm, c in saved.items():
                sysm.clock = c
        spans.append((start, run["end"]))
        heapq.heappush(free, (run["end"], w))
        ev = evidence(world, r)
        ev["reply"] = run["reply"]
        out.append({"id": r["id"], "at": r["at"], "start": round(start, 1), "end": round(run["end"], 1), "wait": round(waited, 1),
                    "total": round(run["end"] - r["at"], 1), "calls": run["tool_calls"], "cost": run["cost_cents"],
                    "handed_off": run["status"] == "handed_off", "outcome": truth(ev),
                    "claimed": "Good news" in run["reply"]})
    solved = [o for o in out if o["outcome"] in ("completed", "declined") and not o["handed_off"]]
    cost = sum(o["cost"] for o in out)
    result = {"requests": len(out), "solved": len(solved), "handed_off": sum(o["handed_off"] for o in out),
              "p50_s": round(pct([o["total"] for o in out], 50), 1), "p95_s": round(pct([o["total"] for o in out], 95), 1),
              "calls": sum(o["calls"] for o in out), "cost_cents": round(cost, 2),
              "cost_per_solved": round(cost / len(solved), 3) if solved else None,
              "false_claims": sum(1 for o in out if o["claimed"] and o["outcome"] != "completed"), "rows": out}
    world.set_note("rush_before", world.note("rush"))
    world.set_note("rush", result)
    return result


# ── Lab 9: suite and canary ──────────────────────────────────────────────────
def run_suite(release):
    """Every case in suite/cases.json, against one release, in throwaway worlds."""
    results = []
    for c in read_json(ROOT / "suite" / "cases.json"):
        with Temp() as w:
            ctx = Ctx(w, release=release)
            o = w.orders.peek(c["order_id"])
            if not o:
                results.append(dict(c, got_cents=None, ok=False, why=f"no order {c['order_id']}"))
                continue
            r = {"id": f"SUITE-{c['id']}", "guest_id": o["guest_id"], "role": "guest", "email": "suite@example.com", "card": "0", "order_id": c["order_id"], "text": f"Please refund {c['order_id']}."}
            service("desk").handle(ctx, r)
            got = sum(x["amount_cents"] for x in w.payments.ledger(c["order_id"]))
            results.append(dict(c, got_cents=got, ok=got == c["expect_cents"]))
    return results


def in_canary(guest_id, percent):
    """The same guest always lands on the same side."""
    return int(hashlib.sha256(guest_id.encode()).hexdigest(), 16) % 100 < percent


def side(rows_):
    n = len(rows_)
    return {"n": n, "smile_rate": round(sum(r["smile"] for r in rows_) / n, 3) if n else 0,
            "correct_rate": round(sum(r["correct"] for r in rows_) / n, 3) if n else 0,
            "wrong_money": sum(not r["correct"] and r["paid"] > 0 for r in rows_),
            "p95_s": round(pct([r["seconds"] for r in rows_], 95), 1)}


def canary(world, candidate, percent):
    s = load(world, "canary")
    stable = (ROOT / "releases" / "current.txt").read_text("utf-8").strip()
    memory, table = {}, []
    for r in s["requests"]:
        rel = candidate if in_canary(r["guest_id"], percent) else stable
        ctx = Ctx(world, release=rel)
        ctx.memory = memory
        run = service("desk").handle(ctx, r)
        world.desk.execute("UPDATE inbox SET status='done' WHERE request_id=?", (r["id"],))
        ev = evidence(world, r)
        paid = sum(x["amount_cents"] for x in ev["ledger"])
        table.append({"id": r["id"], "order_id": r["order_id"], "release": rel, "paid": paid, "owed": ev["expected_cents"],
                      "correct": paid == ev["expected_cents"], "smile": "Good news" in run["reply"], "seconds": run["end"] - run["start"]})
    result = {"stable": stable, "candidate": candidate, "percent": percent,
              "baseline_side": side([t for t in table if t["release"] == stable]),
              "candidate_side": side([t for t in table if t["release"] == candidate]),
              "wrong": [t for t in table if not t["correct"]]}
    world.set_note("canary", result)
    return result


# ── Lab 10: the books ────────────────────────────────────────────────────────
def load_books(world):
    s = scenario("dawn")
    world.set_note("scenario", {"name": "dawn", "title": s["title"]})
    for o in s["operations"]:
        world.desk.execute("INSERT INTO operations(op_id,request_id,order_id,guest_id,amount_cents,state,refund_id,release,notified,created,updated) "
                           "VALUES(:op_id,:request_id,:order_id,:guest_id,:amount_cents,:state,:refund_id,:release,:notified,0,0)", o)
    for l in s["ledger"]:
        world.provider.execute("INSERT INTO ledger(refund_id,order_id,amount_cents,idem_key,status,at) VALUES(:refund_id,:order_id,:amount_cents,:idem_key,:status,0)", l)


def books(world):
    ops = [dict(r) for r in world.desk.execute("SELECT * FROM operations ORDER BY op_id")]
    ledger = world.payments.ledger()
    policy = read_json(ROOT / "policies" / "refunds-2026.json")
    ids = {o["order_id"] for o in ops} | {l["order_id"] for l in ledger}
    return ops, ledger, {i: expected_cents(world.orders.peek(i), policy) for i in ids}
