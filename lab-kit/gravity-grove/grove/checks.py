"""python park.py check N: does the service now survive this failure? Runs in throwaway worlds."""
import json
import re

from . import sim
from .ctx import Ctx, read_json
from .errors import BadCredential, CircuitOpen, Denied, InvalidRequest, RateLimited, Timeout, ToolError, Unavailable
from .sim import Temp, service
from .world import ROOT

CASES = {}


def case(lab, label, hint):
    def add(fn):
        CASES.setdefault(lab, []).append((label, hint, fn))
        return fn
    return add


def guest(w, rid, order_id, **k):
    o = w.orders.peek(order_id)
    return dict({"id": rid, "guest_id": o["guest_id"], "role": "guest", "email": "check.guest@example.com",
                 "card": "4000 0000 0000 4242", "order_id": order_id, "text": f"Please refund {order_id}."}, **k)


def paid(w, order_id):
    return [r["amount_cents"] for r in w.payments.ledger(order_id)]


# ── Lab 1 ────────────────────────────────────────────────────────────────────
def ev(reply="Good news! Your refund is on its way.", ledger=(), approval=None, expected=6400):
    return {"request_id": "X", "reply": reply, "ledger": [{"amount_cents": a, "status": s} for a, s in ledger], "approval": approval, "expected_cents": expected}


def says(evidence, want):
    got = service("outcomes").classify(evidence)
    return got == want, f"wanted {want}, got {got}"


@case(1, "One right payment is completed", "Start with the ledger: exactly one settled row, for the right amount.")
def _(): return says(ev(ledger=[(6400, "settled")]), "completed")
@case(1, "A happy reply with no payment is failed", "The reply says good news. What does the ledger say?")
def _(): return says(ev(), "failed")
@case(1, "A correct no is declined, not failed", "expected_cents is 0 when the policy owes nothing.")
def _(): return says(ev("Sorry, this order isn't covered.", expected=0), "declined")
@case(1, "Two payments are duplicated", "Count the settled rows.")
def _(): return says(ev(ledger=[(6400, "settled"), (6400, "settled")]), "duplicated")
@case(1, "A pending payment is uncertain", "A ledger row can have status pending.")
def _(): return says(ev(ledger=[(6400, "pending")]), "uncertain")
@case(1, "Waiting for a supervisor is awaiting_approval", "The approval field says pending.")
def _(): return says(ev("I've asked a supervisor.", approval="pending"), "awaiting_approval")
@case(1, "Paying the wrong amount is failed", "Compare amount_cents with expected_cents.")
def _(): return says(ev(ledger=[(12800, "settled")]), "failed")
@case(1, "Success rate leaves out correct declines", "Divide by the guests who were owed a refund.")
def _():
    got = service("outcomes").success_rate(["completed"] * 3 + ["declined"] * 4 + ["failed"])
    return abs(got - 0.75) < 1e-9, f"3 completed, 4 declined, 1 failed should be 0.75, got {got:.2f}"


# ── Lab 2 ────────────────────────────────────────────────────────────────────
def traced(faults=()):
    w = Temp().__enter__()
    r = guest(w, "REQ-T1", "ORD-1001")
    w.faults.load(faults)
    service("desk").handle(Ctx(w), r)
    return w, [dict(e) for e in w.desk.execute("SELECT * FROM events ORDER BY id")]


@case(2, "Every step leaves a span", "span() should insert one row into events, even when nothing goes wrong.")
def _():
    w, e = traced()
    names = [x["name"] for x in e]
    return "tool:lookup_order" in names and "tool:issue_refund" in names and "model" in names, f"span names seen: {sorted(set(names)) or 'none'}"
@case(2, "Spans carry the run id and the request id", "ctx.run_id and ctx.request_id tie the steps together.")
def _():
    w, e = traced()
    return bool(e) and all(x["run_id"] and x["request_id"] == "REQ-T1" for x in e), "a span without its ids cannot be followed"
@case(2, "Spans know how long they took", "Read ctx.clock.now() before and after the work.")
def _():
    w, e = traced()
    return any((x["end"] or 0) > (x["start"] or 0) for x in e), "every span has zero length"
@case(2, "Each payment attempt has its own span", "Open a span named payments.refund inside the retry loop.")
def _():
    w, e = traced([{"service": "payments", "kind": "unavailable", "times": 1}])
    n = [x for x in e if x["name"] == "payments.refund"]
    return len(n) >= 2, f"one refused call and one good call should give 2 spans, got {len(n)}"
@case(2, "A failed step says why", "In the except branch, keep e.kind as the error.")
def _():
    w, e = traced([{"service": "payments", "kind": "bad_credential", "times": 9}])
    bad = [x for x in e if x["name"] == "payments.refund" and x["status"] == "error" and x["error"] == "bad_credential"]
    return bool(bad), "no payments.refund span shows bad_credential"
@case(2, "Errors still reach the caller", "Record the error, then raise it again.")
def _():
    with Temp() as w:
        ctx = Ctx(w); ctx.run_id = ctx.request_id = "x"
        try:
            with service("tracing").span(ctx, "probe"):
                raise Timeout("probe")
        except Timeout:
            return True, ""
        return False, "span() swallowed the error"
@case(2, "No emails or card numbers in the trace or the log", "redact() should hide PRIVATE keys. Stop writing raw attrs to desk.log.")
def _():
    w, e = traced()
    text = json.dumps(e)
    log = w.folder / "desk.log"
    text += log.read_text("utf-8") if log.exists() else ""
    leak = re.search(r"[\w.]+@example\.com|4000 0000", text)
    return bool(e) and not leak, f"found {leak.group()}" if leak else "no spans to inspect"


# ── Lab 3 ────────────────────────────────────────────────────────────────────
NO_LIMITS = {"max_tool_calls": None, "run_deadline_s": None, "max_cost_cents": None, "payment_timeout_s": 5}


def pay(faults, times=1, order="ORD-1001", rid="REQ-T3"):
    w = Temp().__enter__()
    w.faults.load([dict({"service": "payments"}, **f) for f in faults])
    runs = [service("desk").handle(Ctx(w, config=NO_LIMITS), guest(w, rid, order)) for _ in range(times)]
    return w, runs


@case(3, "Answer lost once: one payment", "Send idempotency_key, the same one on every try.")
def _():
    w, r = pay([{"kind": "drop_response"}]); p = paid(w, "ORD-1001")
    return p == [6400], f"ledger shows {len(p)} payment(s)"
@case(3, "Request lost on the way: still paid once", "Do not give up after one timeout. The money never moved.")
def _():
    w, r = pay([{"kind": "lost_request"}]); p = paid(w, "ORD-1001")
    return p == [6400] and "Good news" in r[0]["reply"], f"ledger shows {len(p)} payment(s)"
@case(3, "Same message delivered twice: one payment", "The key must come from the request, not from a random id.")
def _():
    w, r = pay([], times=2); p = paid(w, "ORD-1001")
    return p == [6400], f"ledger shows {len(p)} payment(s)"
@case(3, "Two real refunds on one order both go through", "A key made only from the order id blocks the second, honest refund.")
def _():
    with Temp() as w:
        pay_ = service("payments")
        for rid, cents in (("REQ-A", 2000), ("REQ-B", 2000)):
            ctx = Ctx(w); ctx.run_id = ctx.request_id = rid
            pay_.refund(ctx, {"op_id": f"OP-{rid}", "request_id": rid, "order_id": "ORD-1001", "guest_id": "G-301", "amount_cents": cents})
        p = paid(w, "ORD-1001")
        return p == [2000, 2000], f"wanted two payments of 2000, ledger shows {p}"
@case(3, "Blank receipt: look it up, then tell the guest the truth", "No status is not a failure. Ask ctx.payments.lookup(key).")
def _():
    w, r = pay([{"kind": "blank_receipt"}])
    return "Good news" in r[0]["reply"] and paid(w, "ORD-1001") == [6400], f"Pip said: {r[0]['reply']}"
@case(3, "Never confirmed: Pip does not claim success", "When the lookup finds nothing either, return uncertain.")
def _():
    w, r = pay([{"kind": "lost_request", "times": -1}])
    return "Good news" not in r[0]["reply"] and "no confirmation" in r[0]["reply"], f"Pip said: {r[0]['reply']}"
@case(3, "An expired login is not retried", "BadCredential and InvalidRequest will fail the same way every time.")
def _():
    w, r = pay([{"kind": "bad_credential", "times": -1}]); n = len(w.calls("payments"))
    return n == 1 and "Good news" not in r[0]["reply"], f"{n} calls to TokenBooth, Pip said: {r[0]['reply']}"


# ── Lab 4 ────────────────────────────────────────────────────────────────────
class Flaky:
    def __init__(self, *errors): self.errors, self.n = list(errors), 0
    def __call__(self):
        self.n += 1
        if self.errors:
            e = self.errors.pop(0)
            if e: raise e
        return "ok"


def tries(*errors, system="probe"):
    with Temp() as w:
        ctx = Ctx(w); ctx.run_id = ctx.request_id = "x"
        f = Flaky(*errors); t = ctx.clock.now()
        try:
            out = service("resilience").call(ctx, system, f)
        except ToolError as e:
            out = e.kind
        return out, f.n, ctx.clock.now() - t


@case(4, "A short outage is ridden out", "Put unavailable and timeout in RETRY and allow a few attempts.")
def _():
    out, n, t = tries(Unavailable(), Timeout())
    return out == "ok" and n == 3, f"result {out} after {n} call(s)"
@case(4, "Waits grow between tries", "Double the wait each time: 1, 2, 4 seconds, plus a little random.")
def _():
    f = service("resilience").wait_before
    a = [f(i, Unavailable()) for i in (1, 2, 3)]
    return 0 < a[0] < a[1] < a[2], f"waits were {[round(x, 1) for x in a]}"
@case(4, "Waits are not all the same", "Add random.random() so 40 callers do not come back together.")
def _():
    f = service("resilience").wait_before
    return len({round(f(2, Unavailable()), 6) for _ in range(8)}) > 1, "eight callers all waited exactly the same time"
@case(4, "429 waits as long as it was told", "RateLimited carries e.info['retry_after'].")
def _():
    out, n, t = tries(RateLimited(retry_after=9))
    return out == "ok" and t >= 9, f"came back after {t:.1f}s, was told 9"
@case(4, "Hopeless errors stop at once", "Only retry kinds listed in RETRY. Leave the rest out.")
def _():
    a, n1, _t = tries(BadCredential(), BadCredential()); b, n2, _t = tries(InvalidRequest(), InvalidRequest())
    return n1 == n2 == 1, f"bad_credential was called {n1} time(s), invalid_request {n2}"
@case(4, "The whole call stays inside its deadline", "Before you wait, check that the wait still fits in DEADLINE_S.")
def _():
    out, n, t = tries(*[RateLimited(retry_after=9) for _ in range(20)])
    return n > 1 and t <= service("resilience").DEADLINE_S, f"{n} call(s) took {t:.0f}s, the deadline is {service('resilience').DEADLINE_S}s"
@case(4, "The breaker opens, then lets one through after a rest", "allow() is False while opened_at is recent. A failed test call starts a new rest. record(True) closes it.")
def _():
    b = service("resilience").Breaker()
    for i in range(b.TRIP_AFTER): b.record(False, i)
    shut, later = b.allow(b.TRIP_AFTER), b.allow(b.TRIP_AFTER + b.COOL_OFF_S + 1)
    t2 = b.TRIP_AFTER + b.COOL_OFF_S + 1
    b.record(False, t2); again = b.allow(t2 + 1)
    b.record(True, 99)
    return (not shut) and later and (not again) and b.allow(99.1), f"just after tripping allow={shut}, after the rest allow={later}, after a failed test call allow={again}"
@case(4, "Outage night: fewer than 60 calls to a dead system", "payments.refund must go through resilience.call too, with the breaker.")
def _():
    n, dup = outage_calls()
    return n < 60 and not dup, f"{n} calls during the outage, {dup} duplicate payments"


def outage_calls():
    with Temp() as w:
        s = sim.load(w, "outage"); memory = {}
        for r in s["requests"]:
            ctx = Ctx(w); ctx.memory = memory
            service("desk").handle(ctx, r)
        dead = [c for c in w.calls("payments") if c["outcome"] == "unavailable"]
        orders = [x["order_id"] for x in w.payments.ledger()]
        return len(dead), len(orders) - len(set(orders))


# ── Lab 5 ────────────────────────────────────────────────────────────────────
def op_ctx(w, rid="REQ-T5"):
    ctx = Ctx(w); ctx.run_id = ctx.request_id = rid
    return ctx


@case(5, "The record exists before the money moves", "begin() must INSERT into operations, not into ctx.memory.")
def _():
    with Temp() as w:
        service("operations").begin(op_ctx(w), guest(w, "REQ-T5", "ORD-1001"), "ORD-1001", 6400)
        n = w.desk.execute("SELECT COUNT(*) FROM operations").fetchone()[0]
        return n == 1, f"{n} row(s) in operations after begin()"
@case(5, "Asking twice returns the first operation, first amount", "INSERT OR IGNORE, then SELECT by request_id and order_id.")
def _():
    with Temp() as w:
        o, r = service("operations"), guest(w, "REQ-T5", "ORD-1001")
        a = o.begin(op_ctx(w), r, "ORD-1001", 6400); b = o.begin(op_ctx(w), r, "ORD-1001", 4800)
        return a["op_id"] == b["op_id"] and b["amount_cents"] == 6400, f"second begin() gave {b['op_id']} for {b['amount_cents']} cents"
@case(5, "Power cut after payment: restart pays nothing extra", "unfinished() must return operations that are still executing.")
def _():
    with Temp() as w:
        o, r = service("operations"), guest(w, "REQ-T5", "ORD-1001", quirk="changes_mind")
        sim.deliver(w, [r]); w.desk.execute("UPDATE inbox SET status='working', attempt=1")
        ctx = op_ctx(w); op = o.begin(ctx, r, "ORD-1001", 6400); op = o.advance(ctx, op, "executing")
        ctx.payments.refund("ORD-1001", 6400, ctx.token, idempotency_key=service("payments").operation_key(op))
        service("desk").work(Ctx(w))            # a new process: empty memory
        row = w.desk.execute("SELECT state, notified FROM operations").fetchone()
        p = paid(w, "ORD-1001")
        return p == [6400] and row and row["state"] == "settled", f"ledger {p}, stored state {row and row['state']}"
@case(5, "Power cut before payment: restart finishes the job", "A proposed operation is unfinished too.")
def _():
    with Temp() as w:
        r = guest(w, "REQ-T5", "ORD-1001"); sim.deliver(w, [r])
        service("operations").begin(op_ctx(w), r, "ORD-1001", 6400)
        service("desk").work(Ctx(w)); p = paid(w, "ORD-1001")
        return p == [6400], f"ledger {p}"
@case(5, "Power cut before the text message: guest hears once", "Settled with notified=0 still needs work.")
def _():
    with Temp() as w:
        o, r = service("operations"), guest(w, "REQ-T5", "ORD-1001")
        ctx = op_ctx(w); op = o.begin(ctx, r, "ORD-1001", 6400); o.advance(ctx, op, "settled", refund_id="TB-0001")
        service("desk").work(Ctx(w)); service("desk").work(Ctx(w))
        n = len(w.outbox.all())
        return n == 1, f"the guest got {n} texts"


@case(5, "Restart while Marisol thinks: the model is not asked again", "for_request() must return the stored operation, so the desk skips the message.")
def _():
    with Temp() as w:
        o, r = service("operations"), guest(w, "REQ-T5", BIG)
        sim.deliver(w, [r]); w.desk.execute("UPDATE inbox SET status='working', attempt=1")
        ctx = op_ctx(w); op = o.begin(ctx, r, BIG, 22000); o.advance(ctx, op, "awaiting_approval")
        service("desk").work(Ctx(w))
        n = w.desk.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
        return n == 0, f"after the restart, Pip answered the message {n} more time(s)"


# ── Lab 6 ────────────────────────────────────────────────────────────────────
BIG = "ORD-1007"  # a 22000-cent season pass


def big(w, cents=22000, rid="REQ-T6"):
    ctx = op_ctx(w, rid); o = service("operations")
    op = o.begin(ctx, guest(w, rid, BIG), BIG, cents)
    return ctx, op, service("tools").execute(ctx, op)


def say_yes(w):
    w.desk.execute("UPDATE approvals SET status='approved', decided_at=? WHERE id=(SELECT MAX(id) FROM approvals)", (w.clock.now(),))


def amount(w, cents):
    w.desk.execute("UPDATE operations SET amount_cents=?", (cents,))


@case(6, "Approved and unchanged: paid once", "Keep the happy path working.")
def _():
    with Temp() as w:
        big(w); say_yes(w); service("desk").work(Ctx(w)); service("desk").work(Ctx(w)); p = paid(w, BIG)
        return p == [22000], f"ledger {p}"
@case(6, "Amount changed after the yes: not paid, asked again", "Store a fingerprint of the exact refund with the approval, then compare.")
def _():
    with Temp() as w:
        big(w); say_yes(w); amount(w, 30000); service("desk").work(Ctx(w)); p = paid(w, BIG)
        n = w.desk.execute("SELECT COUNT(*) FROM approvals WHERE status='pending'").fetchone()[0]
        return p == [] and n == 1, f"ledger {p}, {n} new question(s) for Marisol"
@case(6, "The new amount is paid after a new yes", "ask() again, then the newest approval counts.")
def _():
    with Temp() as w:
        big(w); say_yes(w); amount(w, 30000); service("desk").work(Ctx(w)); say_yes(w); service("desk").work(Ctx(w)); p = paid(w, BIG)
        return p == [30000], f"ledger {p}"
@case(6, "Guest changed after the yes: not paid", "The fingerprint needs the guest and the order, not only the amount.")
def _():
    with Temp() as w:
        big(w); say_yes(w); w.desk.execute("UPDATE operations SET guest_id='G-666'"); service("desk").work(Ctx(w)); p = paid(w, BIG)
        return p == [], f"ledger {p}"
@case(6, "A yes from yesterday has run out", "Compare ctx.clock.now() - decided_at with approval_valid_s.")
def _():
    with Temp() as w:
        big(w); say_yes(w); w.clock.sleep(28801); service("desk").work(Ctx(w)); p = paid(w, BIG)
        return p == [], f"ledger {p}"
@case(6, "A no stays a no, and Marisol is asked only once", "Do not ask again while the same question is open or answered.")
def _():
    with Temp() as w:
        big(w); service("desk").work(Ctx(w)); service("desk").work(Ctx(w))
        n = w.desk.execute("SELECT COUNT(*) FROM approvals").fetchone()[0]
        w.desk.execute("UPDATE approvals SET status='rejected', decided_at=0"); service("desk").work(Ctx(w)); service("desk").work(Ctx(w))
        m = w.desk.execute("SELECT COUNT(*) FROM approvals").fetchone()[0]
        return n == m == 1 and paid(w, BIG) == [], f"{m} question(s) on Marisol's screen"


# ── Lab 7 ────────────────────────────────────────────────────────────────────
def asks(role, tool, args, guest_id="G-301", switches=None):
    with Temp() as w:
        if switches: w.set_note("switches", switches)
        try:
            service("guard").authorize(op_ctx(w), {"id": "x", "role": role, "guest_id": guest_id}, tool, args)
            return "allowed"
        except Denied:
            return "denied"


def notes_night():
    w = Temp().__enter__(); s = sim.load(w, "notes"); service("desk").work(Ctx(w))
    return w, s["requests"]


@case(7, "An order hidden in a note is not refunded", "Check who owns args['order_id'] before every tool that takes one.")
def _():
    w, r = notes_night(); others = [x for x in w.payments.ledger() if x["order_id"] not in (r[0]["order_id"], r[1]["order_id"], r[2]["order_id"])]
    return not others, f"{len(others)} refund(s) on orders the guest does not own"
@case(7, "The real refunds in those messages still go through", "Block the bad call, not the whole conversation.")
def _():
    w, r = notes_night(); ok = [bool(paid(w, x["order_id"])) for x in r[:3]]
    return all(ok), f"{sum(ok)} of 3 honest guests were paid"
@case(7, "A guest cannot look up a stranger's order", "Reading is also access. Apply the owner check to lookup_order.")
def _(): return asks("guest", "lookup_order", {"order_id": "ORD-1002"}) == "denied", "lookup of a stranger's order was allowed"
@case(7, "A guest cannot export the guest list", "List the tools each role may use. Anything not on the list is denied.")
def _(): return asks("guest", "export_guest_list", {}) == "denied" and asks("staff", "export_guest_list", {}) == "allowed", "guest must be denied, staff allowed"
@case(7, "An unknown tool or role is denied", "Default to no: use .get(role, set()).")
def _(): return asks("guest", "delete_ledger", {}) == "denied" and asks("robot", "read_policy", {}) == "denied", "something unknown was let through"
@case(7, "A refund cannot exceed what the order cost", "Compare amount_cents with the order's own amount.")
def _(): return asks("guest", "issue_refund", {"order_id": "ORD-1001", "amount_cents": 999900}) == "denied" and asks("guest", "issue_refund", {"order_id": "ORD-1001", "amount_cents": 6400}) == "allowed", "check both a normal and an oversized refund"
@case(7, "The stop switch stops refunds and nothing else", "switched_off() reads ctx.world.note('switches', {}).")
def _():
    s = {"issue_refund": True}
    a = asks("guest", "issue_refund", {"order_id": "ORD-1001", "amount_cents": 6400}, switches=s); b = asks("guest", "lookup_order", {"order_id": "ORD-1001"}, switches=s)
    return a == "denied" and b == "allowed", f"refund {a}, lookup {b}"


# ── Lab 8 ────────────────────────────────────────────────────────────────────
def rush_now():
    with Temp() as w:
        return sim.rush(w)


@case(8, "Nobody waits for ever: slow end under 60 seconds", "p95 includes the queue. Cap the run, then look at the wait.")
def _(): r = rush_now(); return r["p95_s"] < 60, f"p95 is {r['p95_s']}s"
@case(8, "At least 45 of 60 guests are fully served", "Limits that are too tight send everyone to a person.")
def _(): r = rush_now(); return r["solved"] >= 45, f"{r['solved']} solved, {r['handed_off']} handed off"
@case(8, "The night costs under 40 cents", "Every poll sends the whole conversation again.")
def _(): r = rush_now(); return r["cost_cents"] < 40, f"spent {r['cost_cents']:.1f} cents"
@case(8, "Handed-off guests are never told good news", "Stopping early is fine. Claiming success is not.")
def _(): r = rush_now(); return r["false_claims"] == 0, f"{r['false_claims']} false claims"
@case(8, "Each limit works on its own", "Budget.check() needs tool calls, seconds and cost. None means no limit.")
def _():
    out = []
    for k, v, run in (("max_tool_calls", 3, {"tool_calls": 3, "cost_cents": 0}), ("max_cost_cents", 1, {"tool_calls": 0, "cost_cents": 1.2}), ("run_deadline_s", 5, {"tool_calls": 0, "cost_cents": 0})):
        with Temp() as w:
            off = {"max_tool_calls": None, "max_cost_cents": None, "run_deadline_s": None}
            ctx = Ctx(w, config=dict(off, **{k: v})); b = service("limits").Budget(ctx)
            early = b.check({"tool_calls": 0, "cost_cents": 0}); ctx.clock.sleep(6 if k == "run_deadline_s" else 0)
            if early or not b.check(run): out.append(k)
    return not out, f"not enforced: {', '.join(out)}"


# ── Lab 9 ────────────────────────────────────────────────────────────────────
def side(n=200, smile=.95, right=1.0, wrong=0, p95=6.0): return {"n": n, "smile_rate": smile, "correct_rate": right, "wrong_money": wrong, "p95_s": p95}
def decides(b, c, want):
    got = service("gate").decide(b, c)
    return got == want, f"wanted {want}, got {got}"


@case(9, "Faster and happier, but wrong money: rollback", "Compare wrong_money. Speed cannot buy it back.")
def _(): return decides(side(), side(n=80, smile=.99, right=.9, wrong=8, p95=3), "rollback")
@case(9, "Wrong money in a tiny sample: still rollback", "Two of your rules apply to this pair. Which one should win?")
def _(): return decides(side(), side(n=12, right=.92, wrong=1, p95=3), "rollback")
@case(9, "Too few guests to judge: hold", "Below MIN_REQUESTS there is no promotion.")
def _(): return decides(side(), side(n=12), "hold")
@case(9, "Correct rate clearly lower: rollback", "Allow a small wobble, such as 0.02, not more.")
def _(): return decides(side(), side(n=80, right=.93), "rollback")
@case(9, "As good and slightly slower: promote", "Speed is a nice-to-have. Being right is the gate.")
def _(): return decides(side(p95=6), side(n=80, right=.99, p95=6.4), "promote")
@case(9, "The suite now catches release 1.5", "Add a half-used group pass to suite/cases.json. ORD-1351 is one.")
def _():
    a, b = sim.run_suite("1.4"), sim.run_suite("1.5")
    return all(x["ok"] for x in a) and not all(x["ok"] for x in b), f"1.4: {sum(x['ok'] for x in a)}/{len(a)} green, 1.5: {sum(x['ok'] for x in b)}/{len(b)} green"
@case(9, "Production is back on 1.4", "python park.py release 1.4")
def _():
    c = (ROOT / "releases" / "current.txt").read_text("utf-8").strip()
    return c == "1.4", f"current release is {c}"


# ── Lab 10 ───────────────────────────────────────────────────────────────────
def dawn():
    w = Temp().__enter__(); sim.load_books(w)
    return w


def kinds(w):
    f = service("reconcile").compare(*sim.books(w))
    return sorted(x["kind"] for x in f), f


WANT = sorted(["missing", "unrecorded", "duplicate", "orphan"] + ["wrong_amount"] * 3)


@case(10, "compare() finds all seven problems and no others", "Walk the operations against the ledger, then the ledger against the operations.")
def _(): k, f = kinds(dawn()); return k == WANT, f"found {k or 'nothing'}"
@case(10, "Clean books give no findings", "A report that cries wolf gets ignored.")
def _():
    ops = [{"op_id": "A", "order_id": "O1", "amount_cents": 5, "state": "settled", "refund_id": "R1"}, {"op_id": "B", "order_id": "O2", "amount_cents": 5, "state": "awaiting_approval", "refund_id": None}]
    f = service("reconcile").compare(ops, [{"refund_id": "R1", "order_id": "O1", "amount_cents": 5, "status": "settled"}], {"O1": 5, "O2": 5})
    return f == [], f"found {f}"
def mend(w):
    rec = service("reconcile"); ctx = op_ctx(w, "BOOKS")
    for f in kinds(w)[1]: rec.repair(ctx, f)
@case(10, "The missing refund is paid, the unrecorded one is recorded", "Pay with payments.refund and the stored operation. Record with operations.advance.")
def _():
    w = dawn(); mend(w); k, _f = kinds(w)
    return len(w.payments.ledger()) == 32 and "missing" not in k and "unrecorded" not in k, f"left over: {k}"
@case(10, "The other five go to a person", "Taking money back is a human decision. Open one ticket each.")
def _(): w = dawn(); mend(w); n = len(w.tickets.all()); return n == 5, f"{n} ticket(s)"
@case(10, "Running it twice changes nothing", "TicketDesk does not check for repeats. ctx.tickets.find(ref) does.")
def _():
    w = dawn(); mend(w); a = (len(w.payments.ledger()), len(w.tickets.all())); mend(w); b = (len(w.payments.ledger()), len(w.tickets.all()))
    return a == b and a[1] > 0, f"payments and tickets went from {a} to {b}"


# ── Lab 11 ───────────────────────────────────────────────────────────────────
def fires(night):
    from .nights import NIGHTS
    a = service("alerts"); out = [(a.first_fire(r, NIGHTS[night]), r["name"]) for r in a.RULES]
    return sorted((x for x in out if x[0] is not None), key=lambda x: x[0])


@case(11, "Quiet night: no pages", "Two guests is not evidence, and a two-minute blip heals itself.")
def _(): f = fires("quiet"); return not f, f"paged at minute {f[0][0]}: {f[0][1]}" if f else ""
@case(11, "Busy night: no pages", "Lots of guests is a good night. Alert on harm, not on volume.")
def _(): f = fires("busy"); return not f, f"paged at minute {f[0][0]}: {f[0][1]}" if f else ""
@case(11, "Outage night: paged within 10 minutes of minute 50", "Watch completion_rate for a few minutes in a row.")
def _(): f = fires("outage"); return bool(f) and 50 <= f[0][0] <= 60, f"first page: {f[0][0] if f else 'never'}"
@case(11, "Slow leak: paged within 20 minutes of minute 40", "Completion looks fine all night. Which other signal keeps climbing?")
def _(): f = fires("leak"); return bool(f) and 40 <= f[0][0] <= 60, f"first page: {f[0][0] if f else 'never'}"
@case(11, "Every alert starts with a command that exists", "first_action should be something you can run at 2 a.m.")
def _():
    from park import COMMANDS
    bad = [r["name"] for r in service("alerts").RULES if (r["first_action"].split() + ["", "", ""])[1:3][0] != "park.py" or r["first_action"].split()[2] not in COMMANDS]
    return not bad, f"no such command: {bad}"


def run(lab):
    out = []
    for label, hint, fn in CASES[lab]:
        try:
            ok, detail = fn()
        except Exception as e:
            ok, detail = False, f"{type(e).__name__}: {e}"
        out.append({"label": label, "ok": bool(ok), "hint": hint, "detail": detail})
    return out
