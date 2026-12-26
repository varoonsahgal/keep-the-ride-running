"""The loop that runs Pip. It is already wired: you improve the modules it calls.

  guard      may this tool run at all?          Lab 7
  limits     has this run used up its budget?   Lab 8
  tracing    what happened, step by step?       Lab 2
  tools      the work itself                    Labs 3 to 6
"""
import json

from grove.errors import ToolError

from . import guard, limits, operations, tools, tracing

SYSTEM = "You are Pip, the guest service agent at Gravity Grove. Follow the refund policy. Use tools for facts."


def handle(ctx, request):
    """Answer one guest message. Returns the finished run."""
    ctx.request_id = request["id"]
    ctx.run_id = f"{request['id']}/{request.get('attempt', 1)}"
    budget = limits.Budget(ctx)
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": request["text"]}]
    run = {"run_id": ctx.run_id, "request_id": request["id"], "release": ctx.release, "start": ctx.clock.now(),
           "tool_calls": 0, "cost_cents": 0.0, "status": "answered"}

    for _ in range(40):  # last-ditch stop, so a loop cannot run for ever
        reason = budget.check(run)
        if reason:
            ctx.tickets.open(request.get("order_id"), f"Pip stopped: {reason}", ref=f"handoff:{request['id']}")
            messages.append({"role": "assistant", "content": "This is taking too long, so I've handed you to a person at Guest Services. They have your details."})
            run["status"] = "handed_off"
            break
        with tracing.span(ctx, "model", model=ctx.model.name):
            action = ctx.model.next(messages, request)
            ctx.clock.sleep(ctx.model.spec["latency"])
        run["cost_cents"] += ctx.model.cost_cents(messages, action)
        if action["type"] == "reply":
            messages.append({"role": "assistant", "content": action["text"]})
            break
        run["tool_calls"] += 1
        result = call_tool(ctx, request, action["name"], action["args"])
        messages.append({"role": "tool", "name": action["name"], "args": action["args"], "content": result})
    else:
        messages.append({"role": "assistant", "content": "Sorry, something went wrong."})
        run["status"] = "gave_up"

    run.update(end=ctx.clock.now(), reply=messages[-1]["content"], messages=json.dumps(messages))
    ctx.db.execute(
        "INSERT OR REPLACE INTO runs(run_id,request_id,release,reply,messages,status,start,end,tool_calls,cost_cents) "
        "VALUES(:run_id,:request_id,:release,:reply,:messages,:status,:start,:end,:tool_calls,:cost_cents)", run)
    return run


def call_tool(ctx, request, name, args):
    """Run one tool. Whatever goes wrong, Pip gets a plain answer it can read."""
    try:
        with tracing.span(ctx, f"tool:{name}", email=request["email"], card=request["card"], **args):
            guard.authorize(ctx, request, name, args)
            return tools.TOOLS[name](ctx, request, args)
    except ToolError as e:
        return {"error": e.kind, "message": str(e)}


def work(ctx):
    """Do everything that is waiting. Called for new messages, and again after a restart."""
    for op in operations.unfinished(ctx):
        ctx.request_id, ctx.run_id = op["request_id"], f"{op['request_id']}/resume"
        with tracing.span(ctx, "resume", op_id=op["op_id"], state=op["state"]):
            result = tools.execute(ctx, op)
        if result.get("status") != "awaiting_approval":
            ctx.db.execute("UPDATE inbox SET status='done' WHERE request_id=?", (op["request_id"],))

    waiting = ctx.db.execute("SELECT * FROM inbox WHERE status!='done' ORDER BY seq").fetchall()
    for row in waiting:
        if operations.for_request(ctx, row["request_id"]):
            continue  # already in hand as a stored operation
        ctx.db.execute("UPDATE inbox SET status='working', attempt=attempt+1 WHERE request_id=?", (row["request_id"],))
        request = dict(json.loads(row["body"]), attempt=row["attempt"] + 1)
        handle(ctx, request)
        ctx.db.execute("UPDATE inbox SET status='done' WHERE request_id=?", (row["request_id"],))
