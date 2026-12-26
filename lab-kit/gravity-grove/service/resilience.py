"""Lab 4 · One place that decides: try again, stop, or do not even call.

Every tool goes through call(). Right now it calls once and hopes.
"""

RETRY = set()          # error kinds worth another try
MAX_ATTEMPTS = 1
DEADLINE_S = 20        # total time for one tool, waits included


def wait_before(attempt, error):
    """Seconds to wait before the next try. attempt is 1 after the first failure."""
    return 0


class Breaker:
    """Stops calling a system that keeps failing. One per system, shared by every run."""
    TRIP_AFTER = 5
    COOL_OFF_S = 30

    def __init__(self):
        self.failures = 0
        self.opened_at = None

    def allow(self, now):
        return True

    def record(self, ok, now):
        pass


def breaker_for(ctx, system):
    return ctx.memory.setdefault(f"breaker:{system}", Breaker())


def call(ctx, system, fn):
    return fn()
