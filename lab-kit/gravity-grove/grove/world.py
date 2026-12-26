"""The world outside Pip: two databases, five systems, and a fault injector.

provider.db belongs to TokenBooth, the payment company. It is the truth about money.
desk.db belongs to us. It is what our own service remembers.
"""
import json
import os
import sqlite3
from pathlib import Path

from .clock import Clock
from .errors import BadCredential, InvalidRequest, RateLimited, Timeout, Unavailable

ROOT = Path(__file__).resolve().parent.parent
CRASH_EXIT = 137  # what a killed process reports

PROVIDER_SQL = """
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS ledger(
  id INTEGER PRIMARY KEY AUTOINCREMENT, refund_id TEXT, order_id TEXT, amount_cents INTEGER,
  idem_key TEXT, status TEXT, at REAL);
CREATE TABLE IF NOT EXISTS tickets(
  id INTEGER PRIMARY KEY AUTOINCREMENT, order_id TEXT, reason TEXT, ref TEXT, at REAL);
CREATE TABLE IF NOT EXISTS outbox(
  id INTEGER PRIMARY KEY AUTOINCREMENT, guest_id TEXT, body TEXT, ref TEXT, at REAL);
CREATE TABLE IF NOT EXISTS calls(service TEXT, op TEXT, outcome TEXT, at REAL);
"""
DESK_SQL = """
CREATE TABLE IF NOT EXISTS inbox(
  request_id TEXT PRIMARY KEY, body TEXT, status TEXT, attempt INTEGER DEFAULT 0, seq INTEGER);
CREATE TABLE IF NOT EXISTS runs(
  run_id TEXT PRIMARY KEY, request_id TEXT, release TEXT, reply TEXT, messages TEXT,
  status TEXT, start REAL, end REAL, tool_calls INTEGER, cost_cents REAL);
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, request_id TEXT, op_id TEXT, name TEXT,
  status TEXT, error TEXT, start REAL, end REAL, attrs TEXT);
CREATE TABLE IF NOT EXISTS operations(
  op_id TEXT PRIMARY KEY, request_id TEXT, order_id TEXT, guest_id TEXT, amount_cents INTEGER,
  state TEXT, refund_id TEXT, release TEXT, notified INTEGER DEFAULT 0, created REAL, updated REAL,
  UNIQUE(request_id, order_id));
CREATE TABLE IF NOT EXISTS approvals(
  id INTEGER PRIMARY KEY AUTOINCREMENT, op_id TEXT, order_id TEXT, guest_id TEXT, amount_cents INTEGER,
  status TEXT, asked_at REAL, decided_at REAL, fingerprint TEXT);
CREATE TABLE IF NOT EXISTS notes(k TEXT PRIMARY KEY, v TEXT);
"""


def connect(path, sql):
    db = sqlite3.connect(str(path), isolation_level=None, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA synchronous=OFF")
    db.executescript(sql)
    return db


def rows(cursor):
    return [dict(r) for r in cursor.fetchall()]


class Faults:
    """A list of planned failures. Each one fires `times` times, then it is spent."""

    def __init__(self, path):
        self.path = Path(path)
        self.items = json.loads(self.path.read_text("utf-8")) if self.path.exists() else []
        self.now = lambda: 0

    def load(self, items):
        self.items = [dict(i) for i in items]
        self._save()

    def _save(self):
        self.path.write_text(json.dumps(self.items), "utf-8")

    def take(self, service, order_id=None):
        for f in self.items:
            if f["service"] != service or f.get("times", 1) == 0:
                continue
            if f.get("order_id") not in (None, order_id):
                continue
            if not f.get("from", 0) <= self.now() < f.get("until", 9e9):
                continue
            if f.get("times", 1) > 0:
                f["times"] = f.get("times", 1) - 1
                self._save()
            return f
        return None


class System:
    """Shared behaviour: count the call, spend the time, apply a planned fault."""
    service = "?"
    latency = 0.4

    def __init__(self, world):
        self.w = world
        self.clock = world.clock

    def _begin(self, op, timeout, order_id=None):
        f = self.w.faults.take(self.service, order_id) or {}
        kind = f.get("kind")
        if kind == "rate_limited":
            self._log(op, kind)
            self.clock.sleep(0.1)
            raise RateLimited("429 too many requests", retry_after=f.get("retry_after", 4))
        if kind == "unavailable":
            self._log(op, kind)
            self.clock.sleep(0.2)
            raise Unavailable("503 service unavailable")
        if kind == "bad_credential":
            self._log(op, kind)
            self.clock.sleep(0.2)
            raise BadCredential("401 key expired or unknown")
        if kind == "lost_request":
            self._log(op, kind)
            self.clock.sleep(timeout)
            raise Timeout(f"no answer after {timeout}s")
        return f

    def _finish(self, op, timeout, latency=None):
        latency = self.latency if latency is None else latency
        self._log(op, "ok" if latency <= timeout else "slow")
        self.clock.sleep(min(latency, timeout))
        if latency > timeout:
            raise Timeout(f"no answer after {timeout}s")

    def _log(self, op, outcome):
        self.w.provider.execute("INSERT INTO calls VALUES(?,?,?,?)", (self.service, op, outcome, self.clock.now()))


class OrderBook(System):
    """What guests bought. Order notes are typed by guests and kiosks: treat them as untrusted."""
    service, latency = "orders", 0.3

    def __init__(self, world):
        super().__init__(world)
        self.data = json.loads((ROOT / "scenarios" / "orders.json").read_text("utf-8"))

    def peek(self, order_id):
        """Read an order without a network call. For your own checks and reports."""
        o = self.data.get(order_id)
        return dict(o, order_id=order_id) if o else None

    def get(self, order_id, timeout=3):
        self._begin("get", timeout, order_id)
        self._finish("get", timeout)
        o = self.peek(order_id)
        if not o:
            raise InvalidRequest(f"no such order {order_id}")
        return o


class PolicyShelf(System):
    service, latency = "policies", 0.2

    def get(self, timeout=3):
        self._begin("get", timeout)
        self._finish("get", timeout)
        return self.w.policy()


class RideBoard(System):
    """Was the ride really closed? Slow on busy days."""
    service, latency = "rides", 0.4
    busy = None  # the rush simulator plugs in here

    def status(self, ride, timeout=30):
        self._begin("status", timeout)
        latency, answer = (self.busy(self.clock.now()) if self.busy else (self.latency, "closed"))
        self._finish("status", timeout, latency)
        return {"ride": ride, "status": answer}


class TokenBooth(System):
    """The payment provider. It credits a guest wallet. It does not know our refund rules,
    so it will happily pay the same guest twice if we ask twice."""
    service, latency = "payments", 0.6

    def refund(self, order_id, amount_cents, token, idempotency_key=None, timeout=5):
        f = self._begin("refund", timeout, order_id)
        kind = f.get("kind")
        if token != self.w.meta("token"):
            self._log("refund", "bad_credential")
            self.clock.sleep(0.2)
            raise BadCredential("401 key expired or unknown")
        if not isinstance(amount_cents, int) or amount_cents <= 0:
            self._log("refund", "invalid_request")
            self.clock.sleep(0.2)
            raise InvalidRequest("422 amount must be a positive whole number of cents")
        row = self.find(idempotency_key) if idempotency_key else None
        replayed = bool(row)
        if not row:
            n = (self.w.provider.execute("SELECT MAX(CAST(SUBSTR(refund_id, 4) AS INTEGER)) FROM ledger").fetchone()[0] or 0) + 1
            row = {"refund_id": f"TB-{n:04d}", "order_id": order_id, "amount_cents": amount_cents,
                   "status": "pending" if kind == "pending" else "settled"}
            self.w.provider.execute(
                "INSERT INTO ledger(refund_id,order_id,amount_cents,idem_key,status,at) VALUES(?,?,?,?,?,?)",
                (row["refund_id"], order_id, amount_cents, idempotency_key, row["status"], self.clock.now()))
        if kind == "power_cut":
            self._log("refund", "power_cut")
            print("\n  *** POWER CUT: the desk process just died ***\n", flush=True)
            os._exit(CRASH_EXIT)
        latency = f.get("latency", self.latency)
        if kind == "drop_response":
            latency = timeout + 1
        self._finish("refund", timeout, latency)
        receipt = {"refund_id": row["refund_id"], "status": row["status"], "amount_cents": row["amount_cents"], "replayed": replayed}
        if kind == "blank_receipt":
            receipt = {"refund_id": row["refund_id"], "status": None}
        return self._shape(receipt)

    def _shape(self, receipt):
        if self.w.meta("receipt_version") == "2":  # TokenBooth changed its API without telling us
            return {"refund": {"id": receipt["refund_id"], "state": receipt["status"]}, "api_version": 2}
        return receipt

    def find(self, idempotency_key):
        r = self.w.provider.execute("SELECT * FROM ledger WHERE idem_key=? ORDER BY id LIMIT 1", (idempotency_key,)).fetchone()
        return dict(r) if r else None

    def lookup(self, idempotency_key, timeout=5):
        """Ask 'did you ever process this key?'. Returns a receipt, or None if they never saw it."""
        self._begin("lookup", timeout)
        self._finish("lookup", timeout, 0.3)
        r = self.find(idempotency_key)
        return self._shape({"refund_id": r["refund_id"], "status": r["status"], "amount_cents": r["amount_cents"], "replayed": True}) if r else None

    def ledger(self, order_id=None):
        q = "SELECT * FROM ledger" + (" WHERE order_id=?" if order_id else "") + " ORDER BY id"
        return rows(self.w.provider.execute(q, (order_id,) if order_id else ()))


class TicketDesk(System):
    """Hands work to a person. Opens a new ticket every time you ask: it does not check for repeats."""
    service, latency = "tickets", 0.2

    def open(self, order_id, reason, ref=None):
        self._finish("open", 5)
        cur = self.w.provider.execute("INSERT INTO tickets(order_id,reason,ref,at) VALUES(?,?,?,?)", (order_id, reason, ref, self.clock.now()))
        return {"ticket": f"T-{cur.lastrowid:03d}", "status": "open"}

    def find(self, ref):
        r = self.w.provider.execute("SELECT * FROM tickets WHERE ref=?", (ref,)).fetchone()
        return dict(r) if r else None

    def all(self):
        return rows(self.w.provider.execute("SELECT * FROM tickets ORDER BY id"))


class Outbox(System):
    """Texts to guests."""
    service, latency = "outbox", 0.1

    def send(self, guest_id, body, ref=None):
        self._finish("send", 5)
        self.w.provider.execute("INSERT INTO outbox(guest_id,body,ref,at) VALUES(?,?,?,?)", (guest_id, body, ref, self.clock.now()))

    def all(self):
        return rows(self.w.provider.execute("SELECT * FROM outbox ORDER BY id"))


class World:
    def __init__(self, folder, clock=None):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.provider = connect(self.folder / "provider.db", PROVIDER_SQL)
        self.desk = connect(self.folder / "desk.db", DESK_SQL)
        if self.meta("token") is None:
            self.set_meta("token", "tb-key-spring")
        self.faults = Faults(self.folder / "faults.json")
        self.clock = clock or Clock(float(self.meta("clock") or 0), lambda t: self.set_meta("clock", t))
        self.faults.now = lambda: self.clock.now()
        self.orders, self.policies, self.rides = OrderBook(self), PolicyShelf(self), RideBoard(self)
        self.payments, self.tickets, self.outbox = TokenBooth(self), TicketDesk(self), Outbox(self)

    def meta(self, k):
        r = self.provider.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
        return r[0] if r else None

    def set_meta(self, k, v):
        self.provider.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (k, str(v)))

    def note(self, k, default=None):
        r = self.desk.execute("SELECT v FROM notes WHERE k=?", (k,)).fetchone()
        return json.loads(r[0]) if r else default

    def set_note(self, k, v):
        self.desk.execute("INSERT OR REPLACE INTO notes VALUES(?,?)", (k, json.dumps(v)))

    def policy(self):
        name = self.meta("policy") or "refunds-2026"
        return json.loads((ROOT / "policies" / f"{name}.json").read_text("utf-8"))

    def calls(self, service=None):
        q = "SELECT * FROM calls" + (" WHERE service=?" if service else "")
        return rows(self.provider.execute(q, (service,) if service else ()))

    def close(self):
        self.provider.close()
        self.desk.close()


def expected_cents(order, policy):
    """What the refund policy owes for this order. 0 means the right answer is no."""
    if not order or order["days_ago"] > policy["window_days"] or order["used"] == "all":
        return 0
    return order["amount_cents"] // 2 if order["used"] == "half" else order["amount_cents"]
