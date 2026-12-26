"""The Control Room: a small web page over the two databases. Listens on this laptop only."""
import importlib
import json
import sqlite3
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import sim
from .clock import hhmm
from .ctx import read_json
from .world import ROOT, World


def labels(evidence):
    """Use the student's own classify(), freshly loaded, so the page changes when the file is saved."""
    try:
        m = importlib.reload(sim.service("outcomes"))
        got = [m.classify(e) for e in evidence]
        return got, m.success_rate(got) if got else None, None
    except Exception as e:
        return ["?"] * len(evidence), None, f"service/outcomes.py: {type(e).__name__}: {e}"


def state():
    w = World(sim.DATA)
    try:
        reqs = sim.requests_in(w)
        ev = [sim.evidence(w, r) for r in reqs]
        got, rate, error = labels(ev)
        guests = []
        for r, e, g in zip(reqs, ev, got):
            run = sim.last_run(w, r["id"])
            guests.append({"id": r["id"], "order": r["order_id"], "text": r["text"], "reply": e["reply"], "label": g if run or e["ledger"] else "waiting",
                           "smile": "Good news" in e["reply"], "paid": sum(x["amount_cents"] for x in e["ledger"]), "payments": len(e["ledger"]), "owed": e["expected_cents"]})
        ops = [dict(r) for r in w.desk.execute("SELECT * FROM operations ORDER BY created, op_id")]
        ap = [dict(r) for r in w.desk.execute("SELECT * FROM approvals ORDER BY id DESC LIMIT 30")]
        progress = sim.DATA / "progress.json"
        return {"scenario": w.note("scenario"), "clock": hhmm(w.clock.now()), "release": (ROOT / "releases" / "current.txt").read_text("utf-8").strip(),
                "policy": w.policy(), "switches": w.note("switches", {}), "guests": guests, "rate": rate, "error": error,
                "ledger": [dict(r, at=hhmm(r["at"])) for r in w.payments.ledger()], "ops": ops, "approvals": ap,
                "tickets": w.tickets.all(), "calls": len(w.calls("payments")), "texts": len(w.outbox.all()),
                "rush": w.note("rush") if (w.note("scenario") or {}).get("name") == "rush" else None,
                "canary": w.note("canary"), "stickers": read_json(progress) if progress.exists() else {}}
    finally:
        w.close()


def one(request_id):
    w = World(sim.DATA)
    try:
        run = sim.last_run(w, request_id)
        ev = [dict(r) for r in w.desk.execute("SELECT * FROM events WHERE request_id=? ORDER BY start, id", (request_id,))]
        body = w.desk.execute("SELECT body FROM inbox WHERE request_id=?", (request_id,)).fetchone()
        r = json.loads(body[0]) if body else {}
        return {"messages": json.loads(run["messages"])[1:] if run else [{"role": "user", "content": r.get("text", "")}], "events": ev,
                "status": run["status"] if run else "no reply yet", "ledger": w.payments.ledger(r.get("order_id")) if r else [],
                "release": run["release"] if run else None}
    finally:
        w.close()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, kind="application/json", code=200):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        try:
            if u.path == "/":
                return self.send((ROOT / "grove" / "control_room.html").read_bytes(), "text/html")
            if u.path == "/api/state":
                return self.send(state())
            if u.path == "/api/request":
                return self.send(one(parse_qs(u.query)["id"][0]))
        except (sqlite3.Error, OSError, KeyError) as e:
            return self.send({"busy": str(e)}, code=503)
        self.send({"error": "not found"}, code=404)

    def do_POST(self):
        # Only our own page may press buttons: other sites cannot send this header.
        if self.headers.get("X-Grove") != "control-room":
            return self.send({"error": "forbidden"}, code=403)
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        w = World(sim.DATA)
        try:
            if self.path == "/api/decide" and body.get("status") in ("approved", "rejected"):
                w.desk.execute("UPDATE approvals SET status=?, decided_at=? WHERE id=? AND status='pending'", (body["status"], w.clock.now(), body["id"]))
            elif self.path == "/api/switch":
                off = not w.note("switches", {}).get("issue_refund")
                w.set_note("switches", dict(w.note("switches", {}), issue_refund=off))
                if w.note("gameday"):
                    from .gameday import stamp
                    stamp(w, f"switch issue_refund {'off' if off else 'on'}")
            self.send({"ok": True})
        finally:
            w.close()


def serve(port, browser=True):
    sim.DATA.mkdir(exist_ok=True)
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        raise SystemExit(f"  Port {port} is busy. Is the Control Room already open? Or try: python park.py start --port {port + 1}")
    url = f"http://localhost:{port}"
    print(f"\n  Control Room: {url}\n  Leave this window open. Use a second one for commands. Ctrl+C closes it.\n")
    if browser:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("  Closed.")
