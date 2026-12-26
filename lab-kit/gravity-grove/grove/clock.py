"""A simulated clock. Waiting 30 seconds takes no real time, so an outage fits in a lab."""


class Clock:
    def __init__(self, start=0.0, on_change=None):
        self._now = float(start)
        self._on_change = on_change

    def now(self):
        return self._now

    def sleep(self, seconds):
        if seconds < 0:
            raise ValueError("cannot sleep backwards")
        self._now += seconds
        if self._on_change:
            self._on_change(self._now)


def hhmm(t, opening=9 * 60):
    """Park time: the clock starts at 09:00."""
    s = int(t) + opening * 60
    return f"{s // 3600 % 24:02d}:{s // 60 % 60:02d}:{s % 60:02d}"
