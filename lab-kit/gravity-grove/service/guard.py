"""Lab 7 · What Pip may do, enforced in code. The model asks. This file decides.

Raise Denied("reason") to stop a call. Return nothing to let it through.
request["role"] is "guest" or "staff". request["guest_id"] is who is signed in.
"""
from grove.errors import Denied


def switched_off(ctx, tool):
    """True when someone has thrown the stop switch for this tool."""
    return False


def authorize(ctx, request, tool, args):
    return
