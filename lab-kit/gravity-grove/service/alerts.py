"""Lab 11 · Alerts that mean something.

One minute of the night looks like this:
  {"minute": 12, "requests": 9, "completion_rate": 0.93, "p95_s": 6.1, "uncertain_open": 0, "cost_cents": 14}
"""

RULES = [
    {"name": "Busy park", "signal": "requests", "op": ">", "value": 20, "for_minutes": 1,
     "min_requests": 0, "first_action": "python park.py score"},
]


def broken(rule, minute):
    """Does this one minute break the rule?"""
    v = minute[rule["signal"]]
    return v > rule["value"] if rule["op"] == ">" else v < rule["value"]


def first_fire(rule, night):
    """The minute this rule pages someone, or None if it stays quiet all night."""
    for minute in night:
        if broken(rule, minute):
            return minute["minute"]
    return None
