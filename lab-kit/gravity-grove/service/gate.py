"""Lab 9 · Should this release go to everyone?

baseline and candidate are dicts:
  n            requests answered
  smile_rate   share of replies that sound happy, 0 to 1
  correct_rate share where the money matches the policy, 0 to 1
  wrong_money  how many refunds were for the wrong amount
  p95_s        slow-end response time in seconds
Return "promote", "hold" (not enough evidence yet) or "rollback".
"""
MIN_REQUESTS = 50


def decide(baseline, candidate):
    if candidate["smile_rate"] >= baseline["smile_rate"] and candidate["p95_s"] <= baseline["p95_s"]:
        return "promote"
    return "hold"
