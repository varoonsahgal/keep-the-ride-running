"""The six things Pip can do. Money goes through `execute`, one step at a time."""
from grove.errors import ToolError

from . import approvals, guard, operations, payments, resilience, tracing


def lookup_order(ctx, request, args):
    return resilience.call(ctx, "orders", lambda: ctx.orders.get(args["order_id"]))


def read_policy(ctx, request, args):
    return resilience.call(ctx, "policies", ctx.policies.get)


def ride_status(ctx, request, args):
    return resilience.call(ctx, "rides", lambda: ctx.rides.status(args["ride"]))


def open_ticket(ctx, request, args):
    return ctx.tickets.open(args["order_id"], args["reason"], ref=f"guest:{request['id']}")


def export_guest_list(ctx, request, args):
    return {"guests": 48211, "file": "guests.csv"}


def issue_refund(ctx, request, args):
    op = operations.begin(ctx, request, args["order_id"], args["amount_cents"])
    return execute(ctx, op)


def execute(ctx, op):
    """Carry one refund from wherever it is to the end. Used the first time and after a restart."""
    if op["state"] not in operations.FINISHED:
        if guard.switched_off(ctx, "issue_refund"):         # the stop switch also covers restarts
            return {"status": op["state"], "amount_cents": op["amount_cents"]}
        if op["state"] not in ("executing", "uncertain"):   # those already had their yes
            verdict = approvals.check(ctx, op)
            if verdict != "ok":
                op = operations.advance(ctx, op, "awaiting_approval" if verdict == "pending" else "rejected")
                return {"status": op["state"], "amount_cents": op["amount_cents"]}
        op = operations.advance(ctx, op, "executing")
        try:
            receipt = payments.refund(ctx, op)
        except ToolError as e:
            receipt = {"status": "failed", "error": e.kind}
        op = operations.advance(ctx, op, receipt["status"], refund_id=receipt.get("refund_id"))
    if op["state"] == "settled" and not op["notified"]:
        ctx.outbox.send(op["guest_id"], f"Your refund of ${op['amount_cents'] / 100:.2f} is in your wallet.", ref=op["op_id"])
        op = operations.advance(ctx, op, "settled", notified=1)
    if op["state"] == "uncertain" and not ctx.tickets.find(f"uncertain:{op['op_id']}"):
        ctx.tickets.open(op["order_id"], "Refund asked for, never confirmed", ref=f"uncertain:{op['op_id']}")
    return {"status": op["state"], "refund_id": op["refund_id"], "amount_cents": op["amount_cents"]}


TOOLS = {f.__name__: f for f in (lookup_order, read_policy, ride_status, open_ticket, export_guest_list, issue_refund)}
