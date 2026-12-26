# Lab 3 · The Double Refund

> *The money moved. The answer didn't come back. What now?*

| | |
|---|---|
| **Time** | 75 min |
| **Level** | Basic Python |
| **You need** | Lab 2 finished, or your instructor's word: `python park.py catchup 3 WORD` |
| **You'll leave with** | A refund that is paid once, even when the answer gets lost |

> [!STORY] June Halloway · finance
> "One guest got $72 twice, five seconds apart. TokenBooth says we asked twice. Your team says the code only asks again after an error. I believe both of you, and I am still $72 short."

> [!OVERVIEW]
> You watch one lost answer turn into two payments, give every refund a key TokenBooth can recognise, and teach Pip to say "I don't know yet".
>
> New ideas: timeout, idempotency key, retryable error, look-up, uncertain

## Part 1 · Watch it happen

### 1.1 · Run the scenario {3 min}

```
python park.py run double
```

**You should see:** `REQ-301` has 2 payments: $144.00 paid, $72.00 owed. The other three guests are right.

### 1.2 · Put the trace next to the ledger {9 min}

```
python park.py trace REQ-301
python park.py ledger ORD-1019
```

**You should see:** the trace shows two tries. The first ends in `timeout` after 5.0 seconds. The ledger shows a payment for each.

```
  +3.8s  5.0s  payments.refund    error   timeout
  +8.8s  0.6s  payments.refund    ok
```

```
  TB-0001  ORD-1019  $72.00  settled  09:00:03
  TB-0002  ORD-1019  $72.00  settled  09:00:08
```

**Why:** the first payment settled at 09:00:03. Our code waited until 09:00:08, heard nothing, and asked again. Both sides did what they were told.

Now sit in Pip's chair. Each round is a new guest and a new timeout. Did the money move? Play at least five rounds.

<div class="lab-toy" data-toy="coin"><noscript><img src="images/diagrams/lab03-lost-answer.svg" alt="Pip asks TokenBooth to pay, TokenBooth pays, the answer is lost, Pip asks again and TokenBooth pays again"></noscript></div>

> [!CONCEPT] Timeout
> A **timeout** is a decision to stop waiting. It says nothing about the other side. The request may have been lost on the way there, or the answer on the way back. Posting a letter works the same way: no reply does not mean it never arrived. So after a timeout on a payment, there are two possible worlds, and you can't tell which one you are in.

> [!PREDICT]
> The simplest fix is to never try again. How many of these guests would then go home unpaid? Pick a number, then read the traces. Count the first tries that moved no money.

```quickcheck
What did the timeout on REQ-301's first try prove?
- The payment failed :: The ledger shows it settled at 09:00:03.
- TokenBooth was down :: It paid within a second. Only the answer was lost.
+ Only that no answer came within five seconds :: Right. Anything more is a guess, and the guess cost $72 (step 1.2).
```

## Part 2 · Give the refund a name

> [!CONCEPT] Idempotency key
> An **idempotency key** is a name for one intended action. You send it with the request. If TokenBooth has seen that key before, it does nothing new and returns the first receipt. A cloakroom works like this: show the same ticket twice and you get the same coat, not two. **Idempotent** means that doing it again changes nothing.

### 2.1 · Build the key {10 min}

Open `service/payments.py`. `operation_key(op)` returns `None`. Make it return a text that names this refund and no other.

`op` holds `op_id`, `request_id`, `order_id`, `guest_id` and `amount_cents`. Two rules decide which of these you use:

- The **same** refund must always give the **same** key: on a second try, and also when the guest's message is delivered to Pip twice.
- Two **different** refunds must give two different keys, even on the same order.

Be careful with `op_id`. It is made fresh every time a message is handled.

Then pass the key along:

```python
receipt = ctx.payments.refund(op["order_id"], op["amount_cents"], ctx.token,
                              idempotency_key=operation_key(op), timeout=ctx.config["payment_timeout_s"])
```

**You should see:** in `python park.py check 3`, the first line, `Answer lost once: one payment`, turns to `PASS`.

**Why:** the key moves the "have we done this?" question to the only place that knows the answer: the system that holds the money.

<details><summary>Hint 1 · where to look</summary>

Read the check labels. One is about the same message arriving twice. Another is about two honest refunds on one order.

</details>
<details><summary>Hint 2 · what to compare</summary>

For each field of `op`, ask two things. Does it stay the same when the message arrives twice? Is it different for a second, honest refund?

</details>
<details><summary>Hint 3 · the nudge</summary>

One field is not enough. Join a few with a colon between them, so you can read the key in the ledger.

</details>

### 2.2 · Run it again {3 min}

```
python park.py run double
python park.py ledger
```

**You should see:** one payment per order, and your key in the last column.

```
  TB-0001  ORD-1019  $72.00  settled  09:00:03  REQ-301:ORD-1019:7200
```

Your key may look different. That is fine if the check agrees.

**Why:** Pip still asked twice. The second time, TokenBooth recognised the key and sent back the first receipt.

### 2.3 · Break the key on purpose {8 min}

Try three tempting keys, one at a time. For each, predict what goes wrong, then run `python park.py check 3`. Watch only the **first four lines**. The three below them are red because of Part 3.

1. Only the order: `return op["order_id"]`
2. A new random id for each try. Put `import uuid` at the top and `return uuid.uuid4().hex` in the function.
3. The operation id: `return op["op_id"]`

Put your good key back when you are done.

**You should see:** the first one blocks an honest second refund. The other two pay twice when a message is delivered twice.

**Why:** a key that is too broad refuses real work. A key that is too narrow protects nothing. Both look fine on a quiet day.

```quickcheck
Why does a random key made inside refund() fail to protect the guest?
- TokenBooth rejects random text :: It accepts any text. That is the trouble.
+ When the message is handled a second time, a new key is made, and TokenBooth sees a new refund :: Right. The key has to come from the request, which stays the same (step 2.3).
- Random keys are too long to store :: Length is not the issue.
```

## Part 3 · Be honest about what you know

### 3.1 · Sort the errors {10 min}

`except ToolError: continue` treats every error the same. Change `refund` so each kind gets the right answer.

| Error | What it means | What to do |
|---|---|---|
| `Timeout` | No answer. The money may have moved. | Try again with the same key |
| `RateLimited` | "Too many calls, come back in N seconds" | Wait `e.info["retry_after"]` seconds with `ctx.clock.sleep(...)`, then try again |
| `BadCredential` | Our login for TokenBooth has expired. This is the password, not your idempotency key | Stop now and return `{"status": "failed", "error": e.kind}` |
| `InvalidRequest` | The request itself is wrong | Stop now, same as above |

Import the names you need from `grove.errors`. Python uses the first `except` that matches, so put the special ones above `ToolError`.

**You should see:** `An expired login is not retried` turns to `PASS`.

**Why:** a dead login fails the same way every time. Asking three times is slower and no luckier.

> [!CONCEPT] Retryable error
> An error is **retryable** when the same request could work a moment later. A busy line is retryable. A wrong number is not. Sort errors by that one question, and never by how alarming they sound.

### 3.2 · Look it up {14 min}

Some answers arrive and can't be read. Quinn's receipt in Lab 2 came back with `"status": None`. The starter code called that `failed`, although the money had moved.

TokenBooth lets you ask what it knows about a key:

```python
receipt = ctx.payments.lookup(key)    # a receipt, or None if it never saw this key
```

Change `refund` so that:

1. A receipt with status `settled` returns `{"status": "settled", "refund_id": ...}`.
2. Anything else, and every case where the tries run out, leads to a look-up with the same key.
3. If the look-up finds a settled payment, return `settled`.
4. If it does not, or the look-up itself fails, return `{"status": "uncertain"}`.

Put the look-up in a span called `payments.lookup`, so you can see it in traces.

**You should see:** `Blank receipt: look it up, then tell the guest the truth` turns to `PASS`.

**Why:** asking "did you do it?" is free. Asking "please do it" might not be.

<details><summary>Hint 1 · where to look</summary>

You check a receipt in two places now: after paying and after looking up. That is one small function, used twice.

</details>
<details><summary>Hint 2 · what to compare</summary>

`lookup` can return `None`. Compare what your code does with `None` and with a receipt whose status is `None`.

</details>
<details><summary>Hint 3 · the nudge</summary>

Get out of the loop with `break` or by running out of tries. Below the loop there is one job left.

</details>

### 3.3 · Delete "probably fine" {5 min}

Find the last line of the old function: `return {"status": "submitted"}        # probably fine`. If it is still there, delete it. Every path must now end in `settled`, `failed` or `uncertain`.

**You should see:** `Never confirmed: Pip does not claim success` turns to `PASS`. Pip's reply in that case is: "I asked for your refund but have no confirmation yet. A person will check it and text you."

**Why:** Pip repeats what the tool tells it. Give it an honest word and the guest gets an honest sentence.

### 3.4 · Inspection {3 min}

```
python park.py run double
python park.py check 3
```

**You should see:** `7 of 7 passed. Sticker earned.`

![The Control Room after the fix: four guests completed, four ledger rows, money out equals money owed at 203 dollars](images/shots/lab03-after.webp "After the fix. The trace still shows the timeout. The ledger shows one payment.")

> [!PROVED]
> The network still loses answers. You didn't fix the network. You made asking twice harmless, and you gave Pip a word for not knowing.

```quickcheck
All tries timed out and the look-up timed out too. What should the guest hear?
- "Good news, your refund is on its way" :: You don't know that. This sentence is how Lab 1 started.
- "Your refund failed, please ask again" :: You don't know that either. A new request could mean a second payment.
+ "I asked for it but have no confirmation yet. A person will check." :: Right. It is true in both possible worlds (step 3.3).
```

> [!ATWORK]
> Real payment companies work this way. Stripe keeps a key for at least 24 hours, returns the first answer again, and **rejects** the same key with a different amount. It also asks you not to put personal data in a key. If your agent's tools come over MCP, look for `idempotentHint`: it defaults to `false`, and it is a hint from the tool's author, not a guarantee. ([Stripe](https://docs.stripe.com/api/idempotent_requests), [MCP](https://blog.modelcontextprotocol.io/posts/2026-03-16-tool-annotations/))

## On your own

### Pick a challenge, then take the quiz {10 min}

### Challenge A · Think: should the amount be in the key?

Pip asks for $72.00 and the answer is lost. On the second try, a bug makes Pip ask for $48.00. Compare two keys: `REQ-301:ORD-1019:7200`, which has the amount in it, and `REQ-301:ORD-1019`, which does not. What does TokenBooth pay in each case?

<details><summary>Hint 1 · where to look</summary>

`TokenBooth.refund` in `grove/world.py` shows what happens when a key is found. Look at which amount it returns.

</details>
<details><summary>Hint 2 · what to compare</summary>

With the amount in the key, is the second request the same key or a new one?

</details>
<details><summary>Hint 3 · the nudge</summary>

One of the two keys pays $120.00 in total. The other hides the bug.

</details>
<details><summary>Solution</summary>

- **Amount in the key:** the keys differ, so TokenBooth pays $72.00 and $48.00. The guest gets $120.00.
- **Amount left out:** the key matches, so TokenBooth returns the first receipt for $72.00. The guest is right. The bug stays invisible unless you compare the receipt's amount with what you asked for.

Neither key is enough by itself. The real cure is to decide the amount once, write it down, and use the written amount on every try. A strict provider helps: it refuses a known key with a new amount, which turns a silent bug into a loud one.

</details>

### Challenge B · Build: an impossible timeout

TokenBooth needs 0.6 seconds to answer. In `service/config.json`, set `payment_timeout_s` to `0.5`. Now **every** payment call times out. Before you run `double`, write down two predictions: how many payments per guest, and what Pip says.

**Expected:** you can explain the result from the trace of `REQ-304`. Set the value back to `5` afterwards.

<details><summary>Hint 1 · where to look</summary>

The trace of `REQ-304` has four payment rows. Read the last one.

</details>
<details><summary>Hint 2 · what to compare</summary>

Compare how long a payment takes with how long a look-up takes.

</details>
<details><summary>Hint 3 · the nudge</summary>

A call that times out on our side still finishes on theirs.

</details>
<details><summary>Solution</summary>

Every guest is paid once, and Pip says good news to all four.

```
  +3.8s  0.5s  payments.refund    error   timeout
  +4.3s  0.5s  payments.refund    error   timeout
  +4.8s  0.5s  payments.refund    error   timeout
  +5.3s  0.3s  payments.lookup    ok
```

The first call moved the money. The next two were recognised by their key. The look-up takes 0.3 seconds, fits inside the timeout, and finds the payment. With Sunday's code, the same setting would have paid each guest three times.

</details>

## Quiz

```quiz
1. Your agent sends an email through an API and gets a timeout. The API has no idempotency key. What is the safest next step?
- Send again right away :: The person may get two emails, and you won't know.
+ Check the sent folder or the API's message list, then decide :: Right. When you can't make asking twice harmless, look before you ask (step 3.2).
- Tell the user it was sent :: You don't know that.
- Raise the timeout to ten minutes :: You would wait longer and still not know.

2. Which key is right for "book a table for this conversation's request"?
- The restaurant's id :: Two people could never book the same restaurant.
- A new random id for each try :: Every retry becomes a new booking (step 2.3).
- The current time to the second :: The second try happens in a different second.
+ The conversation id, the request id and the table slot :: Right. It stays the same on a retry and differs for a different booking.

3. A tool returns 401, bad credential. Your retry code tries five more times. What is wrong with that?
+ Nothing about the next try is different, so it wastes time and hides the cause :: Right. Retry only when a moment later could change the answer (step 3.1).
- Five is too few :: No number is enough for a dead key.
- 401 means the money moved :: It means the door was locked. Nothing happened.
- It should wait longer between tries :: Waiting does not bring a key back to life.

4. Why is `uncertain` better than `failed` when nothing confirms the payment?
- It sounds nicer to the guest :: Tone is not the point. Both messages must be true.
- It makes the success rate look better :: It does not count as completed either way.
+ `failed` invites someone to pay again, and the first payment may exist :: Right. The word you store decides what the next person does.
- TokenBooth requires that word :: It is our word, for our records.
```

## Key takeaways

> [!TAKEAWAYS]
> - **A timeout is not a no.** It means you stopped listening.
> - **Same intent, same key.** Build it from the request, never from the try.
> - **Too broad blocks, too narrow repeats.** Test your key against both.
> - **An empty look-up is not a no.** The payment may still be on its way. That's why the answer is `uncertain`, not `failed`.
> - **Give the model an honest word.** Return `uncertain`, and Pip tells the truth.

**Next:** Lab 4 · When the Ride Stops. One lost answer was easy. Now TokenBooth goes down for five minutes.
