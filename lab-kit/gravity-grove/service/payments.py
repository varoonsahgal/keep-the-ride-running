"""Lab 3 · Move the money once.

op is one refund operation: op_id, request_id, order_id, guest_id, amount_cents.
Return a dict with a "status": "settled", "uncertain" or "failed".
"""
from grove.errors import ToolError


def operation_key(op):
    """The same refund must always produce the same key."""
    return None


def refund(ctx, op):
    for attempt in range(3):
        try:
            receipt = ctx.payments.refund(op["order_id"], op["amount_cents"], ctx.token,
                                          timeout=ctx.config["payment_timeout_s"])
        except ToolError:
            continue                      # just try again
        if not receipt.get("status"):
            return {"status": "failed"}
        return receipt
    return {"status": "submitted"}        # probably fine
