"""Lab 8 · A budget for every run, and a door policy for the queue.

The numbers live in config.json, so you can change them without changing code.
"""


class Budget:
    def __init__(self, ctx):
        self.ctx = ctx
        self.started = ctx.clock.now()

    def check(self, run):
        """Called before every step. Return a short reason to stop, or None to carry on.
        run has tool_calls and cost_cents so far."""
        return None


def admit(ctx, waited_s):
    """May this guest still join, after waiting this long? False means hand over to a person now."""
    return True
