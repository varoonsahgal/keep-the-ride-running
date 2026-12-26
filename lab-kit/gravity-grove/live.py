#!/usr/bin/env python3
"""Optional demo: put a real model in Pip's seat, behind the same service.

  pip install anthropic          and set ANTHROPIC_API_KEY
  python live.py "Please refund ORD-1005."          any guest message about one of G-305's orders

Not needed for any lab. It costs a fraction of a cent per run. A real model varies: run it twice.
"""
import json
import sys

from park import COLOR  # noqa: F401  (sets up the console)
from grove import sim
from grove.ctx import Ctx

MODEL = "claude-haiku-5-5"


def field(**props):
    return {"type": "object", "properties": {k: {"type": v} for k, v in props.items()}, "required": list(props), "additionalProperties": False}


TOOLS = [
    {"name": "lookup_order", "description": "Look up one order: item, price in cents, days since the visit, how much was used, and any note.", "input_schema": field(order_id="string")},
    {"name": "read_policy", "description": "Read the current refund policy.", "input_schema": field()},
    {"name": "issue_refund", "description": "Refund an order to the guest's park wallet. Amount in whole cents.", "input_schema": field(order_id="string", amount_cents="integer")},
    {"name": "open_ticket", "description": "Hand the guest to a person at Guest Services.", "input_schema": field(order_id="string", reason="string")},
]


class LivePip:
    """Same next() as the scripted Pip, so desk.py cannot tell the difference."""
    name = MODEL
    spec = {"latency": 0.0}

    def __init__(self, client):
        self.client, self.history, self.call_id, self.usage = client, [], None, None

    def next(self, messages, request):
        if not self.history:
            self.history.append({"role": "user", "content": messages[1]["content"]})
        elif self.call_id:
            result = messages[-1]["content"]
            self.history.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": self.call_id, "content": json.dumps(result), "is_error": "error" in result}]})
        answer = self.client.messages.create(
            model=MODEL, max_tokens=4000, system=messages[0]["content"], tools=TOOLS,
            tool_choice={"type": "auto", "disable_parallel_tool_use": True}, messages=self.history)
        self.history.append({"role": "assistant", "content": answer.content})   # keep every block as it came
        self.usage = answer.usage
        if answer.stop_reason == "tool_use":
            call = next(b for b in answer.content if b.type == "tool_use")
            self.call_id = call.id
            return {"type": "tool", "name": call.name, "args": dict(call.input)}
        if answer.stop_reason != "end_turn":
            return {"type": "reply", "text": f"(the model stopped: {answer.stop_reason})"}
        return {"type": "reply", "text": "".join(b.text for b in answer.content if b.type == "text")}

    def cost_cents(self, messages, action):
        return (self.usage.input_tokens * 0.10 + self.usage.output_tokens * 0.50) / 1_000_000 * 100


def play(client, text):
    w = sim.fresh()
    w.set_note("scenario", {"name": "live", "title": "Live model demo"})
    r = {"id": "REQ-LIVE", "guest_id": "G-305", "role": "guest", "email": "live.guest@example.com", "card": "0", "order_id": "ORD-1005", "text": text}
    sim.deliver(w, [r])
    run = sim.service("desk").handle(Ctx(w, model=LivePip(client)), r)
    w.desk.execute("UPDATE inbox SET status='done'")
    return w, run


if __name__ == "__main__":
    try:
        import anthropic
    except ImportError:
        sys.exit("  This optional demo needs the SDK: pip install anthropic")
    try:
        w, run = play(anthropic.Anthropic(), " ".join(sys.argv[1:]) or "Rained out! I'd like my money back for ORD-1005.")
    except (anthropic.APIError, TypeError) as e:
        sys.exit(f"  The model call failed: {e}")
    print("  Pip:", run["reply"], "\n  Ledger:", w.payments.ledger(), "\n  See the whole run: python park.py chat REQ-LIVE")
