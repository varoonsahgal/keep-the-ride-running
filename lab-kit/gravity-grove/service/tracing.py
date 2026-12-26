"""Lab 2 · A record of what happened, step by step.

A span is one timed step: a name, a start, an end, and whether it worked.
Store one with ctx.db: the `events` table has these columns
  run_id, request_id, op_id, name, status, error, start, end, attrs (JSON text)
"""
import json
from contextlib import contextmanager

from grove.errors import ToolError

PRIVATE = ()


def redact(attrs):
    """Return a copy of attrs that is safe to keep."""
    return dict(attrs)


@contextmanager
def span(ctx, name, **attrs):
    # The demo team's version: a line of text, with the guest's email in it.
    ctx.log(f"{name.split(':')[0]} call {attrs}")
    try:
        yield attrs
    except ToolError:
        ctx.log("something went wrong")
        raise
