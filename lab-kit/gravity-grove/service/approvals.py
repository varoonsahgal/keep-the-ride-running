"""Lab 6 · A supervisor's yes covers one exact refund, for a limited time.

The `approvals` table: id, op_id, order_id, guest_id, amount_cents, status
("pending", "approved", "rejected"), asked_at, decided_at, fingerprint.
"""


def latest(ctx, op):
    r = ctx.db.execute("SELECT * FROM approvals WHERE op_id=? ORDER BY id DESC LIMIT 1", (op["op_id"],)).fetchone()
    return dict(r) if r else None


def ask(ctx, op):
    """Put a request on Marisol's screen."""
    ctx.db.execute(
        "INSERT INTO approvals(op_id,order_id,guest_id,amount_cents,status,asked_at) VALUES(?,?,?,?,'pending',?)",
        (op["op_id"], op["order_id"], op["guest_id"], op["amount_cents"], ctx.clock.now()))


def check(ctx, op):
    """Return "ok", "pending" or "rejected"."""
    if op["amount_cents"] <= ctx.config["approval_over_cents"]:
        return "ok"
    row = latest(ctx, op)
    if row is None:
        ask(ctx, op)
        return "pending"
    return {"approved": "ok"}.get(row["status"], row["status"])
