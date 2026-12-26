# Lab 2 · Follow the Ticket

> *Three guests make the same complaint. They have three different problems.*

| | |
|---|---|
| **Time** | 60 min |
| **Level** | Basic Python |
| **You need** | Lab 1 finished, or your instructor's word: `python park.py catchup 2 WORD` |
| **You'll leave with** | A trace for every request, and three diagnoses you can prove |

> [!STORY] Marisol Vega · guest services supervisor
> "Rosa, Otis and Quinn are at my counter. All three say something is wrong with their refund. I asked the demo team what happened and they sent me a log file. It says *something went wrong*. I had worked that out."

> [!OVERVIEW]
> You swap a useless log for a trace, look inside the payment step, and name the first wrong step for each of the three guests.
>
> New ideas: log, trace, span, parent and child, redaction, first wrong step

## Part 1 · Try with what you have

### 1.1 · Run Sunday {3 min}

```
python park.py run sunday
```

**You should see:** six guests. Rosa is `REQ-202`, Otis is `REQ-204` and Quinn is `REQ-206`.

```
  request  order     Pip said   payments  paid    owed
  REQ-202  ORD-1014  Good news  0         $0.00   $64.00
  REQ-204  ORD-1016  Good news  0         $0.00   $64.00
  REQ-206  ORD-1018  no         1         $64.00  $64.00
```

**Why:** look at Quinn. Pip said no, and TokenBooth paid $64.00. This time the reply is wrong in the other direction.

### 1.2 · Read the log {5 min}

Open `data/desk.log` in your editor. Give yourself three minutes to answer one question: why was Rosa not paid?

**You should see:** lines like these, with nothing to say which guest they belong to, how long they took or whether they worked.

```
tool call {'email': 'rosa.014@example.com', 'card': '4000 0000 0000 8577', 'order_id': 'ORD-1014'}
model call {'model': 'pip-standard'}
tool call {'email': 'rosa.014@example.com', 'card': '4000 0000 0000 8577'}
```

**Why:** the log has guest emails and card numbers in it, and it still can't answer the question. That is the worst of both worlds.

```quickcheck
What does this log lack that would have let you follow Rosa's request?
- More lines, with every variable printed :: More of the same lines would make it harder. The problem is that they aren't connected.
+ An id on every line that ties the steps of one request together :: Right. Without a shared id you have a pile of events, not a story.
- The guest's phone number :: That makes the privacy problem bigger and the question no easier.
```

## Part 2 · Record every step

![A request as a tree: model, lookup_order, model, issue_refund, with two payment attempts nested under issue_refund](images/diagrams/lab02-span-tree.svg "One trace. Each bar is a span. The payment attempts sit under the tool that made them.")

> [!CONCEPT] Trace and span
> A **span** is one timed step: a name, a start, an end, and whether it worked. A **trace** is all the spans of one request. Think of a parcel tracking page: each scan is a span, the whole journey is the trace. When one span starts another, they are **parent and child**. In Gravity Grove, `issue_refund` is the parent and each call to TokenBooth is its child.

### 2.1 · Store a span {14 min}

Open `service/tracing.py`. The function `span` wraps every step Pip takes. The code inside a `with span(...)` block runs at the line that says `yield attrs`.

Right now `span` writes a line of text and forgets the rest. Change it so that every step adds one row to the `events` table, whether the step worked or not.

This is the plumbing. The decisions are yours:

```python
ctx.db.execute(
    "INSERT INTO events(run_id,request_id,op_id,name,status,error,start,end,attrs) VALUES(?,?,?,?,?,?,?,?,?)",
    (ctx.run_id, ctx.request_id, attrs.get("op_id"), name, status, error, start, ctx.clock.now(), json.dumps(redact(attrs))))
```

Your code must decide:

1. When to read `ctx.clock.now()` for `start`.
2. What `status` and `error` are when all goes well (`"ok"` and `None`), and when a `ToolError` arrives. Every `ToolError` has a `kind`, such as `"timeout"`.
3. Where the insert goes, so it runs in both cases.
4. What to do with the error afterwards.

Then run Sunday again and look at Rosa:

```
python park.py run sunday
python park.py trace REQ-202
```

**You should see:** seven rows for `REQ-202`, each with a start, a duration and a status. The emails are still there. You fix that next.

**Why:** with a name, a time and a status on every step, you can read a request from top to bottom like a receipt.

<details><summary>Hint 1 · where to look</summary>

Python has a block that runs after `try`, whether or not there was an error. That is where the insert belongs.

</details>
<details><summary>Hint 2 · what to compare</summary>

Run `python park.py check 2`. If `Errors still reach the caller` fails, compare your `except` branch with the one that was there before.

</details>
<details><summary>Hint 3 · the nudge</summary>

Set `status` and `error` to their happy values before the `try`. Change them only in the `except` branch. The insert then reads whatever they are.

</details>

### 2.2 · Hide what you don't need {5 min}

`PRIVATE` is an empty tuple. `redact` copies everything. Fill in `PRIVATE` with the attribute names that identify a guest, and make `redact` replace those values with `"[hidden]"`. Then remove the `ctx.log(...)` lines that print raw attributes.

```
python park.py run sunday
python park.py trace REQ-202
```

**You should see:** `"email": "[hidden]", "card": "[hidden]"` in the details, and the order number still readable.

**Why:** traces get copied into tickets, chats and slide decks. You need the order number to solve the case. You never need the card.

> [!CONCEPT] Redaction
> **Redaction** hides private values before they are stored, not when they are shown. Once a card number is in a trace, it is also in the backups. Keep a short list of names to hide, and apply it at the one place where spans are written.

### 2.3 · Look inside the payment step {8 min}

`issue_refund` is one span, and it hides up to three calls to TokenBooth. Open `service/payments.py` and import your module near the top:

```python
from . import tracing
```

Now wrap the call to `ctx.payments.refund` in a span of its own, and keep the receipt:

```python
with tracing.span(ctx, "payments.refund", op_id=op["op_id"], order_id=op["order_id"], attempt=attempt + 1) as seen:
    receipt = ...
    seen["receipt"] = receipt
```

Decide where the `with` line goes: outside the `for` loop, or inside it.

**You should see:** after another `run sunday`, `python park.py trace REQ-204` shows three `payments.refund` rows, not one.

**Why:** one span per attempt shows retries as they happened. One span around the whole loop would show a single slow step and no reason.

```quickcheck
You put the span around the whole retry loop, not around each try. What do you lose?
- The total time of the payment step :: You would still have that. It is what the outer span measures.
- The order number :: That stays in the attributes either way.
+ How many times it tried, and how each try ended :: Right. Three refused tries and one slow try would look the same (step 2.3).
```

## Part 3 · Solve three cases

> [!CONCEPT] First wrong step
> Read a trace from the top and stop at the first span that surprises you. Later errors are often just the first one travelling. The place where a guest notices a problem is almost never the place where it started.

### 3.1 · Rosa, REQ-202 {5 min}

```
python park.py trace REQ-202
python park.py chat REQ-202
```

Compare the tools Pip used for Rosa with the tools it used for a guest who was paid, such as `REQ-201`. When you have a suspect, name it:

```
python park.py diagnose REQ-202 CAUSE
```

Put one of these words in place of `CAUSE`:

| Cause | Meaning |
|---|---|
| `wrong_tool` | Pip chose the wrong action |
| `expired_key` | TokenBooth refused our login |
| `lost_receipt` | TokenBooth paid, and our code couldn't read the answer |

**You should see:** `Yes. That is the first place it went wrong.` when you name the right cause.

**Why:** every span in Rosa's trace says `ok`. Nothing broke. Pip did the wrong thing perfectly, and only the list of steps can show you that.

### 3.2 · Otis and Quinn {8 min}

Now `REQ-204` and `REQ-206`, without help. For each one, find the first surprising span, then name the cause with `diagnose`.

**You should see:** two more `Yes` lines. Each has a different cause.

**Why:** three guests stood at the same counter with the same complaint. A fix for one would do nothing for the other two.

<details><summary>Hint 1 · where to look</summary>

For Otis, read the `error` column. For Quinn there is no error, so read the `receipt` inside the details.

</details>
<details><summary>Hint 2 · what to compare</summary>

Compare Quinn's receipt with the receipt of `REQ-205`. One field is `null`, which Python calls `None`.

</details>
<details><summary>Hint 3 · the nudge</summary>

`python park.py ledger ORD-1018` tells you whether Quinn's money moved. Then ask what our code believed.

</details>
<details><summary>Compare with ours: Otis in the Control Room</summary>

![A waterfall chart for request REQ-204 with three short red bars labelled bad_credential](images/shots/lab02-trace.webp "Click a guest on the left to see their trace.")

</details>

### 3.3 · Inspection {2 min}

```
python park.py check 2
```

**You should see:** `7 of 7 passed. Sticker earned.`

> [!PROVED]
> Same complaint, three causes: a wrong choice, a dead key and an unreadable receipt. You named each one from evidence, without asking Pip and without guessing.

```quickcheck
Rosa's trace has no red anywhere. What does that tell you?
- The trace is incomplete, because a failure must leave an error :: It is complete. Pip opened a ticket, and the ticket was opened.
+ Every step worked, and one of them was the wrong step :: Right. An agent can fail with a perfect trace. That is new compared with ordinary software (step 3.1).
- Rosa was paid after all :: The ledger has no row for ORD-1014.
```

> [!ATWORK]
> **OpenTelemetry** is the open standard most tracing tools speak. Its rules for AI agents use the same shape as yours: an `invoke_agent` span for the run, `chat` for the model and `execute_tool` for each tool. Those rules are still marked **Development**, so names can change. Pin the version you use. ([Conventions](https://github.com/open-telemetry/semantic-conventions-genai), checked December 2026)

## On your own

### Pick a challenge, then take the quiz {10 min}

### Challenge A · Think: who turned red into green?

In Otis's trace, three `payments.refund` spans are red. Their parent, `tool:issue_refund`, says `ok`. Find the line of code that lost the bad news.

<details><summary>Hint 1 · where to look</summary>

The parent calls `payments.refund` in `service/payments.py`. Read that function to the end.

</details>
<details><summary>Hint 2 · what to compare</summary>

Three errors go into the loop. Look at what comes out after the loop.

</details>
<details><summary>Hint 3 · the nudge</summary>

A comment on that line says how sure its author was.

</details>
<details><summary>Solution</summary>

The last line of the function: `return {"status": "submitted"}        # probably fine`.

The loop catches each error and moves on. After three failures the function returns a cheerful word. The tool sees no exception, so its span is `ok`, and Pip turns "submitted" into "Good news".

Keep the pattern in mind: **a green parent over red children means someone swallowed an error.** You can search a week of traces for it.

</details>

### Challenge B · Build: where does the time go?

Marisol asks if TokenBooth is what makes Pip slow. Your spans know. Save this as `mine.py`, and replace the `...` with a query that prints one line per step name: how many, and total seconds. Sort by time, slowest first.

```python
from park import world

w = world()
for name, n, secs in w.desk.execute("..."):
    print(f"{name:20} {n:3} steps {secs:6} s")
```

**Expected:** six lines for Sunday, and a clear answer for Marisol.

<details><summary>Hint 1 · where to look</summary>

The table is `events`. The columns you need are `name`, `start` and `end`.

</details>
<details><summary>Hint 2 · what to compare</summary>

`end - start` is the length of one span. You want its sum for each name.

</details>
<details><summary>Hint 3 · the nudge</summary>

`GROUP BY name`, with `COUNT(*)` and `SUM(...)`. `ROUND(x, 1)` tidies the seconds.

</details>
<details><summary>Solution</summary>

```sql
SELECT name, COUNT(*), ROUND(SUM(end - start), 1) FROM events GROUP BY name ORDER BY 3 DESC
```

```
model                 24 steps   26.4 s
tool:issue_refund      5 steps    3.3 s
payments.refund        7 steps    3.0 s
tool:lookup_order      6 steps    1.8 s
tool:read_policy       6 steps    1.2 s
tool:open_ticket       1 steps    0.2 s
```

TokenBooth is not the slow part. The model is, by a factor of eight. Don't add `issue_refund` and `payments.refund` together: the second one happens inside the first.

</details>

## Quiz

```quiz
1. A user reports that the agent "didn't do anything". What do you open first?
- The model provider's status page :: Maybe later. You don't know yet that the model was involved.
+ The trace for that user's request id :: Right. Start with the one request you can prove, and read from the top (Part 3).
- The agent's prompt :: Changing the prompt before you know the cause is guessing.
- The last ten error lines in the log :: Rosa's request had no error lines at all.

2. Which attribute is worth keeping in a span?
- The guest's email, so support can find them :: Support can find them through the order. Now the email is in every backup (step 2.2).
- The full card number, in case of a dispute :: Never. This is how a trace becomes a data breach.
+ The order id and the attempt number :: Right. Both help you find the cause, and neither identifies a person on its own.
- Nothing, to be safe :: Then you are back at "something went wrong".

3. A trace shows a tool span marked ok with three failed child spans. What is the best next step?
- Retry the request :: You would repeat the problem, and perhaps the payment.
- Mark the tool as healthy :: The parent is only repeating what it was told.
+ Read the tool's code to see where the errors were swallowed :: Right. The children know something the parent lost (Challenge A).
- Remove the child spans, because they confuse people :: They are the only honest part of the trace.

4. Why does `span` raise the error again after recording it?
+ The code that called it still needs to know that the step failed :: Right. Recording is a side job. If a span swallowed errors, adding tracing would change how the service behaves.
- Python requires it in every except branch :: It does not. Leaving it out is legal and harmful.
- So that the error is recorded twice :: It is recorded once, in the insert.
- To make the trace turn red in the Control Room :: The status column does that.
```

## Key takeaways

> [!TAKEAWAYS]
> - **Read from the top, stop at the first surprise.** The rest is usually an echo.
> - **An agent can fail with every step green.** Two of Sunday's three complaints had no error in the trace. An alert on errors would have found only Otis.
> - **One span per attempt.** Retries you can't see are retries you can't explain.
> - **A green parent over red children** means someone swallowed an error.
> - **Hide private data when you write it,** not when you show it.

**Next:** Lab 3 · The Double Refund. A payment goes through, the answer gets lost, and Pip tries again.
