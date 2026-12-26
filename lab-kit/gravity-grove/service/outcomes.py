"""Lab 1 · What really happened to each request?

`evidence` holds everything we know about one request:
  reply           Pip's last message to the guest
  ledger          TokenBooth's rows for this request's order (a list of dicts: amount_cents, status)
  approval        the newest approval for it: "pending", "approved", "rejected" or None
  expected_cents  what the refund policy owes. 0 means the right answer is no.
"""

OUTCOMES = ("completed", "declined", "awaiting_approval", "uncertain", "duplicated", "failed")


def classify(evidence):
    # The demo team's version. It reads the smile, not the till.
    if "Good news" in evidence["reply"]:
        return "completed"
    return "failed"


def success_rate(outcomes):
    """outcomes is a list of the words above. Returns a number from 0 to 1."""
    return outcomes.count("completed") / len(outcomes)
