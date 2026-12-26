#!/usr/bin/env python3
"""Gravity Grove control desk.   python park.py help"""
import argparse
import json
import os
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
if sys.version_info < (3, 9):
    sys.exit("Gravity Grove needs Python 3.9 or newer. You have " + sys.version.split()[0])
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
sys.dont_write_bytecode = True
if os.name == "nt":
    os.system("")  # lets Windows consoles show colour

from grove import sim                                    # noqa: E402
from grove.clock import hhmm                             # noqa: E402
from grove.ctx import Ctx, read_json                     # noqa: E402
from grove.world import CRASH_EXIT, ROOT, World          # noqa: E402

COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
COMMANDS = {}
PROGRESS = sim.DATA / "progress.json"
STICKERS = ["", "The Smile Score", "Follow the Ticket", "The Double Refund", "When the Ride Stops", "Power Cut", "Approved Yesterday, Changed Today",
            "The Note That Gives Orders", "The Runaway Queue", "Sandbags First", "Count the Till", "Radio Check", "Fireworks Night"]


def paint(text, code):
    return f"\033[{code}m{text}\033[0m" if COLOR else str(text)


def red(t): return paint(t, "31;1")
def green(t): return paint(t, "32;1")
def gold(t): return paint(t, "33;1")
def dim(t): return paint(t, "2")
def money(c): return f"${c / 100:.2f}"


def table(head, body):
    body = [[str(c) for c in r] for r in body]
    wide = [max(len(r[i]) for r in [head] + body) for i in range(len(head))]
    print("  " + dim("  ".join(h.ljust(w) for h, w in zip(head, wide))))
    for r in body:
        line = []
        for c, w in zip(r, wide):
            t = c.ljust(w)
            line.append(green(t) if c in ("completed", "settled", "ok", "approved", "declined") else red(t) if c in ("failed", "duplicated", "error", "uncertain") else t)
        print("  " + "  ".join(line))
    print()


def command(name, help_, *args):
    def add(fn):
        COMMANDS[name] = (fn, help_, args)
        return fn
    return add


def arg(*a, **k):
    return a, k


def world():
    return World(sim.DATA)


def progress():
    return read_json(PROGRESS) if PROGRESS.exists() else {}


# ── Running things ───────────────────────────────────────────────────────────
SCENARIOS = ["saturday", "sunday", "double", "outage", "powercut", "bigpass", "notes"]


@command("doctor", "check that this laptop is ready")
def doctor(a):
    print(f"  {green('ok')} Python {sys.version.split()[0]}")
    import sqlite3
    print(f"  {green('ok')} SQLite {sqlite3.sqlite_version}")
    sim.DATA.mkdir(exist_ok=True)
    (sim.DATA / "probe.txt").write_text("x", "utf-8")
    (sim.DATA / "probe.txt").unlink()
    print(f"  {green('ok')} can write to {sim.DATA.name}/")
    with sim.Temp() as w:
        sim.load(w, "bigpass")
        sim.service("desk").work(Ctx(w))
        print(f"  {green('ok')} Pip answered {len(sim.requests_in(w))} test guests")
    print("\n  Ready. Next: " + gold("python park.py start"))


@command("start", "open the Control Room in your browser", arg("--port", type=int, default=8790), arg("--no-browser", action="store_true"))
def start(a):
    from grove import control_room
    control_room.serve(a.port, not a.no_browser)


@command("run", "play a scenario from a clean start: " + ", ".join(SCENARIOS), arg("scenario", choices=SCENARIOS))
def run(a):
    w = sim.fresh()
    s = sim.load(w, a.scenario)
    print(gold(f"\n  {s['title']}: {len(s['requests'])} guests\n"), flush=True)
    w.close()
    sys.exit(finish_work())


def finish_work():
    """Pip works in a separate process, so a power cut kills Pip and not this window."""
    code = subprocess.run([sys.executable, str(ROOT / "park.py"), "_worker"], cwd=str(ROOT)).returncode
    if code == CRASH_EXIT:
        print(red("  The desk process died.") + " Look at the Control Room, then restart it: " + gold("python park.py work") + "\n")
        return 0
    if code == 0:
        report()
    return code


@command("_worker", "")
def _worker(a):
    sim.service("desk").work(Ctx(world()))


@command("work", "start the desk again and finish whatever is waiting")
def work(a):
    sys.exit(finish_work())


def texted(w, rid):
    """Finished after a restart: the guest got a text, not a chat reply."""
    return w.desk.execute("SELECT 1 FROM operations WHERE request_id=? AND notified=1", (rid,)).fetchone()


def report():
    w = world()
    reqs = sim.requests_in(w)
    if len(reqs) > 14:
        return score(None)
    body = []
    for r in reqs:
        e, last = sim.evidence(w, r), sim.last_run(w, r["id"])
        body.append([r["id"], r["order_id"], "Good news" if "Good news" in e["reply"] else "no" if last else "texted" if texted(w, r["id"]) else "(no reply)", len(e["ledger"]), money(sum(x["amount_cents"] for x in e["ledger"])), money(e["expected_cents"])])
    table(["request", "order", "Pip said", "payments", "paid", "owed"], body)


@command("score", "Pip's score against the ledger")
def score(a):
    w = world()
    ev = [sim.evidence(w, r) for r in sim.requests_in(w)]
    if not ev:
        return print("  Nothing has run yet. Try: python park.py run saturday")
    o = sim.service("outcomes")
    got = [o.classify(e) for e in ev]
    smile = sum("Good news" in e["reply"] for e in ev)
    print(f"\n  Guests                 {len(ev)}")
    print(f"  Happy replies          {smile}  ({smile / len(ev):.0%})")
    print(f"  Success rate, by you   {gold(f'{o.success_rate(got):.0%}')}   (service/outcomes.py)")
    for k in o.OUTCOMES:
        if got.count(k):
            print(f"    {k:<18} {got.count(k)}")
    print(f"  Money out              {money(sum(x['amount_cents'] for x in w.payments.ledger()))}")
    print(f"  Money owed             {money(sum(e['expected_cents'] for e in ev))}")
    print(f"  Calls to TokenBooth    {len(w.calls('payments'))}\n")


@command("ledger", "TokenBooth's own list of payments: the truth about money", arg("order", nargs="?"))
def ledger(a):
    table(["refund", "order", "amount", "status", "time", "idempotency key"],
          [[r["refund_id"], r["order_id"], money(r["amount_cents"]), r["status"], hhmm(r["at"]), r["idem_key"] or "-"] for r in world().payments.ledger(a.order)])


@command("ops", "our own stored operations")
def ops(a):
    table(["operation", "request", "order", "amount", "state", "release", "texted"],
          [[r["op_id"], r["request_id"], r["order_id"], money(r["amount_cents"]), r["state"], r["release"], "yes" if r["notified"] else "no"] for r in world().desk.execute("SELECT * FROM operations ORDER BY created, op_id")])


@command("chat", "one conversation, tools included", arg("request"))
def chat(a):
    r = sim.last_run(world(), a.request)
    if not r:
        return print("  No finished conversation for " + a.request)
    print()
    for m in json.loads(r["messages"])[1:]:
        who = {"user": "Guest", "assistant": "Pip"}.get(m["role"]) or f"  tool {m['name']}"
        print(f"  {gold(who)}: {json.dumps(m['args']) + ' -> ' + json.dumps(m['content']) if m['role'] == 'tool' else m['content']}")
    print()


@command("trace", "every recorded step of one request", arg("request"))
def trace(a):
    w = world()
    ev = [dict(r) for r in w.desk.execute("SELECT * FROM events WHERE request_id=? ORDER BY start, id", (a.request,))]
    if not ev:
        return print("  No spans for " + a.request + ". Until Lab 2, all you have is data/desk.log")
    t0 = min(e["start"] for e in ev)
    ev.sort(key=lambda e: (e["start"], -e["end"], -e["id"]))
    table(["start", "took", "step", "status", "error", "details"],
          [[f"+{e['start'] - t0:.1f}s", f"{e['end'] - e['start']:.1f}s", e["name"], e["status"], e["error"] or "", (e["attrs"] or "")[:220]] for e in ev])


# ── People and switches ──────────────────────────────────────────────────────
def decide(a, status):
    w = world()
    r = w.desk.execute("SELECT * FROM approvals WHERE status='pending' AND (op_id=? OR ?='') ORDER BY id DESC LIMIT 1", (a.operation or "", a.operation or "")).fetchone()
    if not r:
        return print("  Nothing is waiting for a decision.")
    w.desk.execute("UPDATE approvals SET status=?, decided_at=? WHERE id=?", (status, w.clock.now(), r["id"]))
    print(f"  Marisol {status} {money(r['amount_cents'])} for {r['op_id']}. Next: python park.py work")


@command("approve", "Marisol says yes to the newest question", arg("operation", nargs="?"))
def approve(a): decide(a, "approved")


@command("reject", "Marisol says no", arg("operation", nargs="?"))
def reject(a): decide(a, "rejected")


@command("amend", "someone edits the amount of a refund that has not been paid", arg("operation"), arg("cents", type=int))
def amend(a):
    w = world()
    n = w.desk.execute("UPDATE operations SET amount_cents=? WHERE op_id=? AND state IN ('proposed','awaiting_approval')", (a.cents, a.operation)).rowcount
    print(f"  {a.operation} now says {money(a.cents)}" if n else "  No unpaid operation with that id.")


@command("clock", "let time pass in the park", arg("hours", type=float))
def clock(a):
    w = world()
    w.clock.sleep(a.hours * 3600)
    print(f"  {a.hours:g} hour{'' if a.hours == 1 else 's'} later.")


@command("switch", "the stop switch: turn one tool off or on", arg("tool"), arg("state", choices=["on", "off"]))
def switch(a):
    if a.tool not in sim.service("tools").TOOLS:
        return print("  No such tool. Tools: " + ", ".join(sim.service("tools").TOOLS))
    w = world()
    w.set_note("switches", dict(w.note("switches", {}), **{a.tool: a.state == "off"}))
    if w.note("gameday"):
        from grove import gameday
        gameday.stamp(w, f"switch {a.tool} {a.state}")
    print(f"  {a.tool} is {red('OFF') if a.state == 'off' else green('ON')}")


@command("rotate-key", "fetch the current TokenBooth key")
def rotate(a):
    w = world()
    (ROOT / "service" / "credentials.json").write_text(json.dumps({"token": w.meta("token")}) + "\n", "utf-8")
    print("  New key stored in service/credentials.json")


@command("policy", "show the refund policy being served, or put another version on the shelf", arg("version", nargs="?", choices=["refunds-2025", "refunds-2026"]))
def policy(a):
    w = world()
    if a.version:
        w.set_meta("policy", a.version)
    p = w.policy()
    print(f"  Serving {p['version']}: refunds within {p['window_days']} days")


@command("replay", "answer a request again. Refuses if any money already moved", arg("requests", nargs="+"))
def replay(a):
    w = world()
    ids = a.requests
    if ids == ["short"]:
        from grove import gameday
        ids = [r["request"] for r in gameday.audit(w) if r["paid"] == 0 and r["owed"]]
    for rid in ids:
        r = w.desk.execute("SELECT body FROM inbox WHERE request_id=?", (rid,)).fetchone()
        if not r:
            print(f"  {rid}: no such request")
        elif w.payments.ledger(json.loads(r["body"])["order_id"]):
            print(f"  {rid}: money already moved, not replayed")
        else:
            w.desk.execute("DELETE FROM operations WHERE order_id=?", (json.loads(r["body"])["order_id"],))
            w.desk.execute("UPDATE inbox SET status='new' WHERE request_id=?", (rid,))
            print(f"  {rid}: back in the queue")
    print("  Next: python park.py work")


# ── Day 2 and 3 machinery ────────────────────────────────────────────────────
@command("rush", "Lab 8: 60 guests in 10 minutes")
def rush(a):
    w = world()
    before = w.note("rush")
    w.close()
    w = sim.fresh()
    w.set_note("rush", before)
    r = sim.rush(w)
    p = r and before
    rows = [("solved", "solved"), ("handed_off", "handed to a person"), ("p50_s", "typical time, s"), ("p95_s", "slow-end time (p95), s"), ("calls", "tool calls"), ("cost_cents", "model cost, cents"), ("cost_per_solved", "cents per solved guest"), ("false_claims", "false good news")]
    print(gold("\n  Rush hour: 60 guests\n"))
    table(["", "last run", "this run"], [[label, p[k] if p else "-", r[k]] for k, label in rows])


@command("suite", "Lab 9: run the release checks", arg("release"))
def suite(a):
    res = sim.run_suite(a.release)
    for r in res:
        print(f"  {green('pass') if r['ok'] else red('FAIL')}  {r['id']}  {r['about']}" + ("" if r["ok"] else f"   wanted {r['expect_cents']}, got {r['got_cents']}"))
    print(f"\n  Release {a.release}: {sum(r['ok'] for r in res)} of {len(res)} green\n")


@command("canary", "Lab 9: give a release a share of 200 guests", arg("release"), arg("--percent", type=int, default=10))
def canary(a):
    w = sim.fresh()
    r = sim.canary(w, a.release, a.percent)
    b, c = r["baseline_side"], r["candidate_side"]
    print(gold(f"\n  {a.percent}% of guests on {a.release}, the rest on {r['stable']}\n"))
    table(["", r["stable"], a.release], [[k, b[k], c[k]] for k in ("n", "smile_rate", "correct_rate", "wrong_money", "p95_s")])
    print("  Your gate says: " + gold(sim.service("gate").decide(b, c)) + "\n")


@command("release", "show or change the live release", arg("version", nargs="?"))
def release(a):
    f = ROOT / "releases" / "current.txt"
    if a.version:
        if not (ROOT / "releases" / f"{a.version}.json").exists():
            return print("  No manifest for that release.")
        f.write_text(a.version + "\n", "utf-8")
    m = read_json(ROOT / "releases" / f"{f.read_text('utf-8').strip()}.json")
    print("  Live: " + ", ".join(f"{k} {v}" for k, v in m.items() if k != "notes"))


@command("books", "Lab 10: compare operations with the ledger", arg("--dawn", action="store_true", help="load the morning after the rollback"), arg("--repair", action="store_true"))
def books(a):
    w = sim.fresh() if a.dawn else world()
    if a.dawn:
        sim.load_books(w)
    rec = sim.service("reconcile")
    found = rec.compare(*sim.books(w))
    ctx = Ctx(w)
    ctx.run_id = ctx.request_id = "BOOKS"
    if not found:
        return print("  compare() reports no differences.")
    table(["kind", "operation", "order", "refund", "cents", "result"] if a.repair else ["kind", "operation", "order", "refund", "cents"],
          [[f["kind"], f["op_id"] or "-", f["order_id"], f["refund_id"] or "-", f["cents"]] + ([rec.repair(ctx, f)] if a.repair else []) for f in found])


@command("alerts", "Lab 11: play your alert rules over four recorded nights")
def alerts(a):
    from grove.nights import NIGHTS, TROUBLE
    s = sim.service("alerts")
    table(["rule"] + list(NIGHTS), [[r["name"]] + [("-" if (m := s.first_fire(r, n)) is None else f"minute {m}") for n in NIGHTS.values()] for r in s.RULES])
    print("  Real trouble starts: " + ", ".join(f"{k} at minute {v}" for k, v in TROUBLE.items()) + ". Quiet and busy should never page.\n")


@command("nightlog", "Lab 11: read one recorded night", arg("night", choices=["quiet", "busy", "outage", "leak"]), arg("--start", type=int, default=0), arg("--count", type=int, default=15))
def nightlog(a):
    from grove.nights import NIGHTS
    rows = NIGHTS[a.night][a.start:a.start + a.count]
    table(list(rows[0]), [list(r.values()) for r in rows])


# ── Lab 12 ───────────────────────────────────────────────────────────────────
@command("gameday", "Lab 12: Fireworks Night", arg("callsign"))
def gameday_(a):
    from grove import gameday
    w = gameday.start(a.callsign)
    rows = gameday.audit(w)
    print(gold(f"\n  Fireworks Night, {a.callsign.upper()}: wave 1 is over.\n"))
    print(f"  Owed a refund and not paid   {sum(r['short'] for r in rows)}\n  Paid too much                {sum(r['over'] for r in rows)}\n")
    print("  Something is wrong tonight. More guests arrive when you say so: python park.py wave2\n")


@command("wave2", "Lab 12: let 40 more guests in")
def wave2(a):
    from grove import gameday
    w = world()
    if not w.note("gameday"):
        return print("  Start with: python park.py gameday XX00")
    if any(t["what"].startswith("wave 2") for t in w.note("timeline", [])):
        return print("  Wave 2 already came. Use replay and work for guests who still need help.")
    gameday.wave(w, 2, gameday.pick(w.note("gameday")["callsign"]))
    rows = [r for r in gameday.audit(w) if r["wave"] == 2]
    print(f"  Wave 2: {sum(r['paid'] == r['owed'] for r in rows)} of {len(rows)} guests right")


@command("diagnose", "name a cause and the request that proves it", arg("request"), arg("cause"))
def diagnose(a):
    from grove.gameday import CAUSES
    known = ("wrong_tool", "expired_key", "lost_receipt") + CAUSES
    w = world()
    if a.cause not in known:
        return print("  Causes: " + ", ".join(sorted(set(known))))
    if not w.desk.execute("SELECT 1 FROM events WHERE request_id=?", (a.request,)).fetchone():
        return print("  No trace for that request, so no evidence. Pick a request you can show.")
    if w.note("gameday"):
        w.set_note("diagnoses", dict(w.note("diagnoses", {}), **{a.cause: a.request}))
        return print(f"  Noted: {a.cause}, shown by {a.request}. You find out at the end.")
    answers = {"REQ-202": "wrong_tool", "REQ-204": "expired_key", "REQ-206": "lost_receipt"}
    if a.request not in answers:
        return print("  That guest had no complaint.")
    print(green("  Yes. That is the first place it went wrong.") if answers[a.request] == a.cause else red("  Not that one.") + " Read the trace from the top: which step is the first surprise?")


@command("incident", "Lab 12: the note for the director", arg("--overpaid", type=int, required=True), arg("--summary", required=True))
def incident(a):
    world().set_note("incident", {"overpaid": a.overpaid, "summary": a.summary})
    print("  Filed.")


@command("submit", "Lab 12: your scorecard")
def submit(a):
    from grove import gameday
    w = world()
    if not w.note("gameday"):
        return print("  Start with: python park.py gameday XX00")
    s = gameday.score(w)
    print(gold(f"\n  Fireworks Night scorecard, {w.note('gameday')['callsign']}\n"))
    table(["", "points", "of"], [[p[0], p[2], p[1]] for p in s["points"]])
    print(f"  Total {gold(s['total'])} of 100.  Causes named right: {len(s['found'])} of 3")
    if s["loose"]:
        print(red(f"  {len(s['loose'])} guest(s) were paid too much and nobody is on it. That blocks a pass."))
    if s["short"]:
        print(f"  {len(s['short'])} guest(s) are still owed money.")
    print(green("\n  PASSED. The park is open.\n") if s["passed"] else "\n  Not yet. Keep going and submit again.\n")
    if s["passed"]:
        save(12)


# ── Checks ───────────────────────────────────────────────────────────────────
def save(lab):
    p = progress()
    p[str(lab)] = True
    sim.DATA.mkdir(exist_ok=True)
    PROGRESS.write_text(json.dumps(p), "utf-8")


@command("check", "inspect one lab: python park.py check 3", arg("lab", type=int, choices=range(1, 12), metavar="LAB"))
def check(a):
    from grove import checks
    res = checks.run(a.lab)
    print(gold(f"\n  Inspection {a.lab}: {STICKERS[a.lab]}\n"))
    for r in res:
        print(f"  {green('PASS')}  {r['label']}" if r["ok"] else f"  {red('FAIL')}  {r['label']}\n        {r['detail']}\n        {dim('Look at: ' + r['hint'])}")
    n = sum(r["ok"] for r in res)
    print(f"\n  {n} of {len(res)} passed. " + (green("Sticker earned.") if n == len(res) else "Fix the first FAIL, then run it again.") + "\n")
    if n == len(res):
        save(a.lab)
    sys.exit(0 if n == len(res) else 1)


@command("catchup", "install finished files for earlier labs: python park.py catchup 5 WORD", arg("lab", type=int), arg("word"))
def catchup(a):
    from grove import catchup as c
    files, msg = c.catch_up(a.lab, a.word)
    print("  " + (msg if files is None else f"Ready for Lab {a.lab}. Replaced: {', '.join(files)}. Your versions are saved next to them as .mine files."))


@command("reset", "empty the park's data. Your code and stickers stay")
def reset(a):
    sim.fresh()
    print("  The park is empty again. Your code and stickers are untouched.")


@command("help", "this list")
def help_(a):
    print(gold("\n  Gravity Grove control desk\n"))
    for n, (_, h, _a) in COMMANDS.items():
        if h:
            print(f"  python park.py {n:<11} {h}")
    print()


def main():
    ap = argparse.ArgumentParser(prog="python park.py", add_help=False)
    sub = ap.add_subparsers(dest="cmd", metavar="command")
    for n, (fn, h, args) in COMMANDS.items():
        p = sub.add_parser(n, help=h)
        for x, k in args:
            p.add_argument(*x, **k)
        p.set_defaults(fn=fn)
    a = ap.parse_args()
    (a.fn if a.cmd else help_)(a)


if __name__ == "__main__":
    main()
