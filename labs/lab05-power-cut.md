# Lab 5 · Power Cut

> *Pip dies halfway through a refund. When it wakes up, it remembers nothing.*

| | |
|---|---|
| **Time** | 70 min |
| **Level** | Basic Python, a little SQL |
| **You need** | Lab 4 finished, or your instructor's word: `python park.py catchup 5 WORD` |
| **You'll leave with** | A service you can kill halfway through a refund and restart safely |

> [!STORY] Dex Okafor · platform lead
> "Peak season, nine o'clock, and someone plugged a popcorn machine into the wrong socket. The desk went dark for a second. When it came back, Pip picked up the same guest and paid her again. A different amount this time. I would like to stop being afraid of popcorn."

> [!OVERVIEW]
> You kill Pip at the worst moment, watch it pay twice, and move its memory from the process to the database.
>
> New ideas: process memory, durable state, write-ahead record, state machine, resume

## Part 1 · Pull the plug

### 1.1 · Cut the power {4 min}

New day: in your first window, run `python park.py start` again and leave it open. Use the second window for everything else.

```
python park.py run powercut
```

**You should see:** `*** POWER CUT: the desk process just died ***`, and no table of guests.

**Why:** this is a real crash. Pip runs in its own process, and that process was killed just after TokenBooth took the money and before Pip heard back.

### 1.2 · Look at what survived {5 min}

```
python park.py ledger
python park.py ops
```

**You should see:** one payment of $64.00 for `ORD-1063` in the ledger. The operations list is empty.

**Why:** TokenBooth knows about the refund. We don't. Everything Pip knew was in its memory, and that memory is gone.

> [!CONCEPT] Process memory and durable state
> **Process memory** is the variables of a running program. It disappears when the program stops. **Durable state** is written somewhere that outlives the program, such as a database. A waiter who keeps orders in their head is quick, until they go home sick. A waiter who writes them down can be replaced mid-shift.

> [!PREDICT]
> You are about to restart Pip. You added an idempotency key on Day 1. Will the guest be paid twice? Decide, and say why.

### 1.3 · Turn it back on {6 min}

```
python park.py work
python park.py ledger ORD-1063
python park.py chat REQ-501
```

**You should see:** two payments for the same guest, with different amounts and different keys.

```
  TB-0001  ORD-1063  $64.00  settled  REQ-501:ORD-1063:6400
  TB-0002  ORD-1063  $48.00  settled  REQ-501:ORD-1063:4800
```

**Only one payment?** Then your key leaves the amount out, and TokenBooth returned the first receipt. Read the chat: Pip promises $48.00, and the ledger says $64.00. The cause is the same.

**Why:** Pip read the message again and asked the model again. This time the model chose $48.00. A new amount made a new key, and a new key is a new refund.

![The Control Room showing two ledger rows for order ORD-1063, 64 dollars and 48 dollars](images/shots/lab05-before.webp "$112 paid, $64 owed. The box called Our operations is empty: nothing was written down.")

```quickcheck
The idempotency key was there. Why did it not help?
- TokenBooth forgot the key during the power cut :: TokenBooth was never down. Its ledger has both keys.
- The key was random :: It was built from the request, the order and the amount, as it should be.
+ The model was asked again, gave a different amount, and that made a different key :: Right. A key protects one decision. After the restart there were two decisions (step 1.3).
```

## Part 2 · Write it down first

![A timeline with four crash points: before the record, after the record, after the payment and after the text message](images/diagrams/lab05-write-first.svg "Four moments to lose power. After a restart, the record is all you have.")

> [!CONCEPT] Operation, and writing ahead
> An **operation** is our own record of one refund: which request, which order, how much, and how far it got. **Writing ahead** means you store the intention before you act on it. A surgeon marks the right knee before the operation, not after. If you only write after paying, a crash in between leaves money moved and no trace on our side.

### 2.1 · Store the operation {14 min}

Open `service/operations.py`. `begin` builds a dictionary and keeps it in `ctx.memory`. Change it to use the `operations` table.

Here is the pattern, on a table that doesn't exist:

```python
ctx.db.execute("INSERT INTO rides(name, seats) VALUES(?, ?)", ("Comet", 24))
row = ctx.db.execute("SELECT * FROM rides WHERE name = ?", ("Comet",)).fetchone()
```

The columns of `operations` are `op_id`, `request_id`, `order_id`, `guest_id`, `amount_cents`, `state`, `refund_id`, `release`, `notified`, `created` and `updated`. The database allows only **one row per request and order**.

That last fact is your tool. `begin` must:

1. Insert a row with state `proposed`. If a row for this request and order already exists, leave it alone. SQLite has words for that: `INSERT OR IGNORE INTO ...`.
2. Read back the row for this request and order, and return it as a dictionary: `dict(row)`.

**You should see:** two checks turn to `PASS` in `python park.py check 5`: `The record exists before the money moves` and `Asking twice returns the first operation, first amount`.

**Why:** the second time Pip asks, it gets the first answer back. The model may change its mind. The record does not.

<details><summary>Hint 1 · where to look</summary>

The dictionary that `begin` builds today holds almost every value your `INSERT` needs. `ctx.clock.now()` gives you `created` and `updated`.

</details>
<details><summary>Hint 2 · what to compare</summary>

After the insert there may be an older row with a different amount. Compare what you return: the values you were given, or the values in the table.

</details>
<details><summary>Hint 3 · the nudge</summary>

`SELECT` by `request_id` and `order_id`. Don't select by the `op_id` you just made up: if the insert was ignored, that id is not in the table.

</details>

### 2.2 · Move it through its states {8 min}

`advance(ctx, op, state, **fields)` changes a dictionary. Make it update the table and return the fresh row. `fields` may contain `refund_id` and `notified`. Leave a column alone when its field is not given. `COALESCE(?, refund_id)` does that: it takes the first value that isn't empty.

**You should see:** after `python park.py run powercut`, the command `python park.py ops` lists one operation in state `executing`.

```
  operation  request  order     amount  state      release  texted
  OP-31e927  REQ-501  ORD-1063  $64.00  executing  1.4      no
```

Your operation id will be different.

**Why:** the process is dead, and the desk still knows that a refund of $64.00 was under way.

> [!CONCEPT] State machine
> An operation moves through a fixed set of states: `proposed`, sometimes `awaiting_approval`, then `executing`, then `settled`, `uncertain` or `failed`. A list of allowed states and moves is a **state machine**. It turns "what was Pip doing?" into one word you can look up.

```quickcheck
Why is the state set to executing before the call to TokenBooth, and not after?
- Because the call is slow :: Speed doesn't decide the order.
+ If the process dies during the call, executing tells us that money may have moved :: Right. Written after the call, that warning would be lost in the crash (step 2.2).
- TokenBooth reads our state :: It has no access to our database.
```

## Part 3 · Pick up where you left off

### 3.1 · Find the unfinished work {8 min}

When Pip starts, `desk.work` first asks `operations.unfinished(ctx)` for a list. Today it gets an empty one. Return every operation that still needs something.

Two kinds need something:

- Operations that have not reached an end state. `FINISHED` at the top of the file lists the end states.
- Operations that are `settled`, where the guest has not been told yet: `notified = 0`.

**You should see:** `Power cut before the text message: guest hears once` turns to `PASS`.

**Why:** the restart does not need to know what went wrong. It asks the table what is still open and carries on from there.

### 3.2 · Don't start over {3 min}

One gap is left. A refund that waits for Marisol's yes is unfinished, and so is the guest's message. After a restart, Pip would read that message again and ask the model again.

`for_request(ctx, request_id)` tells the desk that a message already has a stored operation. Return that operation, or `None`.

**You should see:** the last red line turns to `PASS`: `Restart while Marisol thinks: the model is not asked again`.

**Why:** when an operation exists, the model has already decided. Asking it again would invite a second opinion about money.

> [!CONCEPT] Resume, don't re-ask
> To **resume** is to continue from the last stored step. The model's answers are not repeatable, so treat each one as a decision: ask once, store it, and act on the stored copy. The model is for deciding. The record is for remembering.

### 3.3 · Cut the power again {7 min}

```
python park.py run powercut
python park.py ops
python park.py work
python park.py ledger
python park.py trace REQ-501
```

**You should see:** one payment for each of the three guests. `REQ-501` now says `texted`: she got a text message in place of a chat reply. Her trace ends with a `resume` step.

**Why:** the restart called TokenBooth a second time with the same key. TokenBooth returned the first receipt. Your Day 1 key and today's record each do half of the job.

### 3.4 · Inspection {3 min}

```
python park.py check 5
```

**You should see:** `6 of 6 passed. Sticker earned.`

> [!PROVED]
> You can now kill Pip at any moment, and the money comes out right. Only the money: TokenBooth recognises a repeated key. Challenge A asks which of Pip's actions has no such protection.

```quickcheck
The process dies right after TokenBooth pays. On restart, what stops a second payment?
- The operation is marked settled :: It is still executing. The crash came before that update.
- The model remembers the first refund :: The model remembers nothing between runs.
+ The stored amount produces the same key, and TokenBooth recognises it :: Right. The record keeps the decision. The key makes repeating it harmless (step 3.3).
```

> [!ATWORK]
> Agent frameworks can save progress for you: LangGraph calls it a checkpoint, Temporal calls it durable execution. Read the small print. When a LangGraph step resumes after a pause for a human, "any code that ran before the interrupt will execute again". Saving progress tells you where you were. It does not make the last step safe to repeat. That part is still your key. ([LangGraph docs](https://docs.langchain.com/oss/python/langgraph/interrupts))

## On your own

### Pick a challenge, then take the quiz {12 min}

### Challenge A · Think: the popcorn machine strikes four times

The power can fail at four moments in `execute` (in `service/tools.py`). For each one, name the state in the table after the crash, and what the restart does.

1. Before `begin` writes the row.
2. After the row is written, before the state is `executing`.
3. After TokenBooth pays, before the state is `settled`.
4. After the text is sent, before `notified` is saved.

One of the four still has a small flaw. Which one?

<details><summary>Hint 1 · where to look</summary>

Read `execute` from top to bottom. Each `advance` is a line where the story is safe on disk.

</details>
<details><summary>Hint 2 · what to compare</summary>

TokenBooth recognises a repeated key. Does the outbox?

</details>
<details><summary>Hint 3 · the nudge</summary>

Think about what the guest sees twice. Then ask how much it hurts.

</details>
<details><summary>Solution</summary>

| Crash | State in the table | On restart |
|---|---|---|
| 1 | no row | The message is handled from the start. Nothing had happened yet. |
| 2 | `proposed` | The refund is paid for the first time. |
| 3 | `executing` | Same key, same receipt, no second payment. |
| 4 | `settled`, `notified = 0` | The text is sent **again**. |

Number 4 is the flaw: the guest gets two texts. There is always a gap between doing something and writing down that you did it. For money you close it with a key. For a text message, two is better than none, so we accept it. Decide this on purpose for every action your agent takes.

</details>

### Challenge B · Build: who is stuck?

Dex wants a list of refunds where money may have moved and nobody has confirmed it for a while. Write `stuck(ctx, older_than_s)` in `service/operations.py`. It returns operations in state `executing` or `uncertain` whose `updated` time is more than that many seconds ago. Save this as `mine.py`:

```python
from park import world
from grove.ctx import Ctx
from service import operations

for op in operations.stuck(Ctx(world()), 600):
    print(op["op_id"], op["request_id"], op["state"])
```

**Expected:** run `powercut`, then `mine.py`: nothing. Then `python park.py clock 1` and `mine.py` again: one line for `REQ-501`. After `python park.py work`: nothing again.

<details><summary>Hint 1 · where to look</summary>

`advance` sets `updated` on every move. Your query compares it with the time now.

</details>
<details><summary>Hint 2 · what to compare</summary>

Now minus `updated`, against `older_than_s`.

</details>
<details><summary>Hint 3 · the nudge</summary>

SQLite can do the subtraction. Pass the time now as a parameter: `? - updated > ?`.

</details>
<details><summary>Solution</summary>

```python
def stuck(ctx, older_than_s):
    return [dict(r) for r in ctx.db.execute(
        "SELECT * FROM operations WHERE state IN ('executing','uncertain') AND ? - updated > ?",
        (ctx.clock.now(), older_than_s))]
```

This is a good first dashboard for any agent that acts. It lists the work that started and never reported back. A healthy service shows an empty list.

</details>

## Quiz

```quiz
1. Your agent books a flight, then a hotel, then a car. The process dies after the hotel. What must the restart know?
- The full chat, so the model can work it out :: The model may decide differently the second time (step 1.3).
+ Which bookings were started, with what details and what key :: Right. Then it can check the hotel, and carry on with the car.
- The time of the crash :: Useful for the report, useless for the traveller.
- Nothing, it should begin again :: That is a second flight and a second hotel.

2. Which order is right for an action that costs money?
- Pay, then write the record :: A crash in between leaves a payment nobody knows about.
+ Write the intention, pay, write the result :: Right. Every crash leaves a note (Part 2).
- Write the result, pay :: A crash in between leaves a record of a payment that never happened.
- Pay, and let the nightly report find it :: The guest will find it first.

3. After a restart, should the model be asked again what to do with an open refund?
- Yes, the situation may have changed :: If the refund should change, a person changes the record. The model's mood should not.
- Yes, models improve over time :: Not between 09:00 and 09:01.
+ No, act on the stored decision :: Right. Ask once, store it, use the stored copy (step 3.2).
- Only when the amount is small :: The size doesn't change the logic.

4. A framework promises that your agent "resumes from the last checkpoint". What do you still have to check?
- Whether the checkpoint is large enough :: Size is rarely the trouble.
- Whether the framework is popular :: Popular tools have the same gap.
+ Whether the step that was running can be repeated safely :: Right. The last step may run twice. Your key decides if that hurts.
- Nothing, that is the whole point of a framework :: It saves progress. It can't see inside your payment company.
```

## Key takeaways

> [!TAKEAWAYS]
> - **A key protects one decision.** Ask the model twice and you have two: $64, then $48, both paid.
> - **Write the intention first.** Then every crash leaves a note.
> - **Ask the model once.** Store its answer and act on the stored copy.
> - **Record plus key.** One keeps the decision, the other makes repeating it harmless.
> - **Look for stuck work.** Started and never confirmed is the most honest dashboard you can build.

**Next:** Lab 6 · Approved Yesterday, Changed Today. The record survives now. But who may change it after Marisol says yes?
