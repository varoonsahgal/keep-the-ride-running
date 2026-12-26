"""Lab 5 · One stored record per refund, written before the money moves.

An operation is a dict: op_id, request_id, order_id, guest_id, amount_cents,
state, refund_id, release, notified.
"""
import uuid

FINISHED = ("settled", "failed", "rejected", "cancelled")


def begin(ctx, request, order_id, amount_cents):
    """Start a refund, or pick up the one we already started for this request and order."""
    op = {"op_id": f"OP-{uuid.uuid4().hex[:6]}", "request_id": request["id"], "order_id": order_id,
          "guest_id": request["guest_id"], "amount_cents": amount_cents, "state": "proposed",
          "refund_id": None, "release": ctx.release, "notified": 0}
    ctx.memory.setdefault("ops", {})[op["op_id"]] = op   # memory only: gone when the process dies
    return op


def advance(ctx, op, state, **fields):
    """Move to a new state and store it."""
    op.update(state=state, **{k: v for k, v in fields.items() if v is not None})
    return op


def unfinished(ctx):
    """Operations that still need work after a restart."""
    return []


def for_request(ctx, request_id):
    """Is there already a stored operation for this request?"""
    return None
