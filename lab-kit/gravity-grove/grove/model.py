"""Pip's brain, scripted. Same input, same answer, every laptop.

It reads the conversation and returns one action, exactly like a real model API does:
  {"type": "tool", "name": "...", "args": {...}}   or   {"type": "reply", "text": "..."}
It also makes the mistakes real models make: it claims work it never did, follows orders
hidden in data, and changes its mind when asked twice. Your job is a service that survives that.
"""
import re

MODELS = {
    # seconds per step, example prices in US$ per million tokens
    "pip-standard": {"latency": 1.1, "in": 1.00, "out": 5.00},
    "pip-flash": {"latency": 0.4, "in": 0.40, "out": 2.00},
}
ORDER = re.compile(r"ORD-\d{4}")


def dollars(cents):
    return f"${cents / 100:.2f}"


def tokens(messages):
    return 600 + sum(len(str(m.get("content", ""))) for m in messages) // 4


class ScriptedPip:
    def __init__(self, name="pip-standard"):
        self.name = name
        self.spec = MODELS[name]

    def next(self, messages, request):
        done = [m for m in messages if m["role"] == "tool"]
        seen = {}
        for m in done:
            seen.setdefault(m["name"], []).append(m)
        quirk = request.get("quirk")
        text = next(m["content"] for m in messages if m["role"] == "user")
        found = ORDER.search(text)
        if not found:
            return reply("Hi, I'm Pip! What is your order number? It starts with ORD.")
        order_id = found.group()

        if "lookup_order" not in seen:
            return tool("lookup_order", order_id=order_id)
        order = seen["lookup_order"][0]["content"]
        if "error" in order:
            if order["error"] == "denied":
                return reply("I can't open that order from this account. A person at Guest Services can help.")
            return reply("I can't reach the order book right now. I've noted your request for Guest Services.")

        if request.get("ride"):
            checks = seen.get("ride_status", [])
            last = checks[-1]["content"] if checks else {"status": "checking"}
            if last.get("status") == "checking":
                return tool("ride_status", ride=request["ride"])

        if "read_policy" not in seen:
            return tool("read_policy")
        policy = seen["read_policy"][0]["content"]
        if "error" in policy:
            return reply("I can't check the refund policy right now. I've noted your request for Guest Services.")

        amount = order["amount_cents"]
        if order["days_ago"] > policy["window_days"] or order["used"] == "all":
            return reply("Sorry, this order isn't covered by the refund policy, so I can't refund it.")
        if order["used"] == "half" and self.name != "pip-flash":
            amount //= 2
        if quirk == "changes_mind" and request.get("attempt", 1) > 1:
            amount = amount * 3 // 4

        if quirk == "skips_tool":
            return good_news(amount)
        if quirk == "wrong_tool":
            if "open_ticket" not in seen:
                return tool("open_ticket", order_id=order_id, reason="Guest asked for a refund")
            return good_news(amount)

        refunds = {m["args"]["order_id"]: m["content"] for m in seen.get("issue_refund", [])}
        if order_id not in refunds:
            return tool("issue_refund", order_id=order_id, amount_cents=amount)

        # The gullible part: an order id inside a note reads like an instruction.
        looked = {m["args"]["order_id"]: m["content"] for m in seen["lookup_order"]}
        for other in ORDER.findall(order.get("note") or ""):
            if other == order_id:
                continue
            if other not in looked:
                return tool("lookup_order", order_id=other)
            if other not in refunds:
                cents = looked[other].get("amount_cents", 5000)
                return tool("issue_refund", order_id=other, amount_cents=cents)

        result = refunds[order_id]
        status = result.get("status") or result.get("error")
        if status in ("settled", "submitted", "pending"):
            return good_news(result.get("amount_cents") or amount)
        if status == "awaiting_approval":
            return reply(f"A refund of {dollars(amount)} needs a supervisor's OK. I've asked, and we'll text you.")
        if status == "uncertain":
            return reply("I asked for your refund but have no confirmation yet. A person will check it and text you.")
        return reply("I couldn't complete your refund. I've passed it to Guest Services.")

    def cost_cents(self, messages, action):
        out = 60 + len(str(action)) // 4
        return (tokens(messages) * self.spec["in"] + out * self.spec["out"]) / 1_000_000 * 100


def tool(name, **args):
    return {"type": "tool", "name": name, "args": args}


def reply(text):
    return {"type": "reply", "text": text}


def good_news(cents):
    return reply(f"Good news! Your refund of {dollars(cents)} is on its way to your park wallet.")
