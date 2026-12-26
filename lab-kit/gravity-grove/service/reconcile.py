"""Lab 10 · Make our records and the provider's ledger agree again.

compare() gets plain lists of dicts:
  ops       op_id, order_id, amount_cents, state, refund_id
  ledger    refund_id, order_id, amount_cents, status
  expected  {order_id: cents the policy owes}
It returns findings: {"kind": ..., "op_id": ..., "order_id": ..., "refund_id": ..., "cents": ...}
kinds: "missing"      we say settled, the ledger has nothing
       "unrecorded"   the ledger has it, our operation does not say settled
       "duplicate"    a second ledger row for one operation's order
       "wrong_amount" settled, but not what the policy owes
       "orphan"       a ledger row for an order we have no operation for
"""


def compare(ops, ledger, expected):
    return []


def repair(ctx, finding):
    """Fix what is safe to fix. Give everything else to a person. Safe to run twice."""
    return "todo"
