# Lab 10 · Count the Till

> *Two lists of the same night. They don't agree, and one of them moved real money.*

| | |
|---|---|
| **Time** | 50 min |
| **Level** | Basic Python |
| **You need** | Lab 9 finished, or your instructor's word: `python park.py catchup 10 WORD` |
| **You'll leave with** | A repair script you can run twice without paying anyone twice |

> [!STORY] June Halloway · finance
> "At closing time every shop in this park counts its till. Then we compare the cash with the receipts. Nobody is offended by it. Now Pip pays out more than all the shops together, and nobody has counted Pip's till since the season opened. I'll make coffee."

> [!OVERVIEW]
> You compare what Pip wrote down with what TokenBooth did, sort the differences, and repair only what is safe to repair.
>
> New ideas: reconciliation, drift, safe repair, human handover

## Part 1 · Look at the night

### 1.1 · Load the dawn books {4 min}

```
python park.py books --dawn
```

**You should see:** `compare() reports no differences.`

**Why:** the starter `compare` always returns an empty list. A check that can't fail always looks like good news.

### 1.2 · Find one by eye {4 min}

```
python park.py ops
python park.py ledger
```

> [!PREDICT]
> Our settled refunds add up to $1,880. TokenBooth's ledger says $2,008. How many refunds are wrong tonight? Pick a number.

Then find **two** differences by eye. Look for an order that appears twice in the ledger, and for one that is in only one of the lists.

**You should see:** at least one order with two payments, near the end of the ledger.

**Why:** now you know what a difference looks like, and why nobody will do this by eye every morning.

> [!CONCEPT] Reconciliation and drift
> **Reconciliation** means comparing two records of the same events and explaining every difference. You do it when you check your bank statement against your receipts. The differences are called **drift**. Some drift is normal in any system that spans two companies. Drift that nobody looks at is how small losses become large ones.

```quickcheck
June asks which of the two lists is right about money. What do you answer?
- Our operations, because we wrote them :: We wrote down what we wanted to happen.
+ TokenBooth's ledger, because that is where money moved :: Right. Our list explains why. Their list says what happened (step 1.2).
- The one with more rows :: More rows can just as well mean more mistakes.
```

## Part 2 · Write the comparison

![Two columns of records joined by lines; five kinds of mismatch are marked in different colours](images/diagrams/lab10-ledger-match.svg "Walk from our list to theirs, then from theirs to ours. The second walk finds what we never knew about.")

### 2.1 · Sort the differences {14 min}

Open `service/reconcile.py`. `compare(ops, ledger, expected)` receives plain lists, so you need no database here. `expected` holds what the policy owes for each order, in cents. Return one finding for each problem:

| kind | What happened | cents |
|---|---|---|
| `missing` | We say settled, the ledger has nothing | our amount |
| `unrecorded` | The ledger has it, our operation doesn't say settled | ledger amount |
| `wrong_amount` | The first payment isn't what the policy owes | paid minus owed |
| `duplicate` | There is a second ledger row for the same order | the extra row |
| `orphan` | The ledger has an order we have no operation for | ledger amount |

Each finding is a dictionary with `kind`, `op_id`, `order_id`, `refund_id` and `cents`. Use `None` where there is nothing to fill in. A missing refund looks like this:

```python
{"kind": "missing", "op_id": op["op_id"], "order_id": op["order_id"],
 "refund_id": None, "cents": op["amount_cents"]}
```

Run `python park.py books --dawn` after each kind you add.

**You should see:** seven findings, once all five kinds are in.

```
  kind          operation  order     refund   cents
  wrong_amount  OP-D05     ORD-1357  TB-0005  6400
  missing       OP-D08     ORD-1360  -        9800
  wrong_amount  OP-D12     ORD-1364  TB-0012  6400
  unrecorded    OP-D16     ORD-1368  TB-0016  6400
  wrong_amount  OP-D20     ORD-1372  TB-0020  6400
  duplicate     OP-D23     ORD-1375  TB-0031  9800
  orphan        -          ORD-1383  TB-0032  6400
```

**Why:** by the totals, the books are only $128 apart. The missing $98 and the duplicate $98 cancel each other out. Seven problems hid behind one small number.

<details><summary>Hint 1 · where to look</summary>

For each operation, collect the ledger rows with the same `order_id`. The number of rows, 0, 1 or 2, already tells you most of the story.

</details>
<details><summary>Hint 2 · what to compare</summary>

One kind can't be found by walking through our operations, however carefully you do it.

</details>
<details><summary>Hint 3 · the nudge</summary>

You need two loops. The second goes through the ledger and asks: do we know this order?

</details>

```quickcheck
Which problem would you never find by going through your own operations one by one?
- The missing refund :: You have the operation. You would see that its payment is absent.
- The wrong amount :: You have both sides to compare.
+ The orphan, because there is no operation to start from :: Right. What you never recorded can only be found from the other side (step 2.1).
```

## Part 3 · Repair with care

> [!CONCEPT] Safe repair
> A **safe repair** finishes something that was already decided, and does no harm if it runs twice. Sending a refund we promised is safe. Taking money back from a guest is a new decision, and it lands on a real person. That one goes to a human, with everything they need in the ticket.

### 3.1 · Fix two kinds, hand over three {14 min}

Write `repair(ctx, finding)`. It returns `"fixed"` or `"ticket"`.

- `missing`: pay it, with the stored operation. `payments.refund(ctx, op)` still uses your key from Day 1. Save the result with `operations.advance`.
- `unrecorded`: no money moves. Update our record so it matches the ledger.
- The other three: open **one** ticket for each. `ctx.tickets.open(order_id, reason, ref=ref)` does not check for repeats. `ctx.tickets.find(ref)` tells you whether a ticket with that `ref` exists.

Loading and saving an operation look like this:

```python
row = ctx.db.execute("SELECT * FROM operations WHERE op_id = ?", (finding["op_id"],)).fetchone()
op = dict(row)
operations.advance(ctx, op, "settled", refund_id="TB-0000")   # put the real refund id here
```

```
python park.py books --repair
```

A repair changes the books. To try again after a change in your code, put the night back first with `python park.py books --dawn`.

**You should see:** the seven findings again with a result column: 2 × `fixed` and 5 × `ticket`.

**Why:** the script does the boring part, and the people get a short list of five decisions with order, reason and amount.

<details><summary>Hint 1 · where to look</summary>

You have done all of this before: paying with a key in Lab 3, moving states in Lab 5, a ticket with a `ref` in Lab 3.

</details>
<details><summary>Hint 2 · what to compare</summary>

A `ref` must be the same tomorrow for the same problem, and different for a different problem.

</details>
<details><summary>Hint 3 · the nudge</summary>

Build the `ref` from facts in the finding. No time, no random number.

</details>

### 3.2 · Run it twice {3 min}

```
python park.py books --repair
```

**You should see:** only the five tickets are listed. The two repairs are gone, because those books now agree. No new payment and no new ticket.

**Why:** repair jobs crash, get scheduled twice and get started by two people at once. Running twice has to be boring.

### 3.3 · Inspection {2 min}

```
python park.py check 10
```

**You should see:** `5 of 5 passed. Sticker earned.`

> [!PROVED]
> You can compare two systems, explain every difference, fix what is safe and hand over the rest. That is the difference between "we rolled back" and "we put it right".

```quickcheck
The script pays the missing refund and crashes before it saves the receipt. You run it again. What happens to that guest?
- They are paid twice :: The ledger has a payment now, so the refund is no longer `missing`.
+ Nothing, because the ledger now shows the payment :: Right. Look first, pay second. Your key is the second lock, for two copies running at once (step 3.1).
- A person gets a ticket :: Only wrong amounts, duplicates and orphans go to a person.
```

> [!ATWORK]
> Check how long your payment company remembers a key. Stripe, for example, may remove idempotency keys **once they are at least 24 hours old**. A repair script that runs three days later with the old key could then pay a second time. So for old cases, look in the ledger first and pay only if nothing is there. Your `compare` does that by design: it finds a refund `missing` only after reading the ledger. ([Stripe docs](https://docs.stripe.com/api/idempotent_requests))

## On your own

### Pick a challenge, then take the quiz {9 min}

### Challenge A · Think: why not take it back?

The script knows that five guests got too much, and exactly how much. TokenBooth can take money out of a wallet. Dex suggests that the script should do it. Name three reasons to say no, and one case where you might say yes.

<details><summary>Hint 1 · where to look</summary>

Look at the orphan. What do you know about it?

</details>
<details><summary>Hint 2 · what to compare</summary>

Compare the two possible mistakes: leaving $64 with a guest who shouldn't have it, and taking $64 from a guest who should.

</details>
<details><summary>Hint 3 · the nudge</summary>

Who has to explain it to the guest?

</details>
<details><summary>Solution</summary>

Reasons to say no:

- **We may be wrong.** The orphan could be a refund that a colleague made by hand at the counter, with good reason.
- **The harm isn't equal.** $64 too much costs the park $64. Money vanishing from a wallet costs a guest's trust, and perhaps their dinner.
- **It is a new decision.** The policy says what to refund. It says nothing about taking money back.

You might say yes when the mistake was found within minutes, the guest hasn't seen the money yet, and the terms allow it. Even then, let a person approve the batch.

</details>

### Challenge B · Build: one number for the director

Nana Osei wants to know how much was overpaid last night, in total. Save this as `mine.py` and complete it:

```python
from park import world
from grove import sim
from service import reconcile

findings = reconcile.compare(*sim.books(world()))
total = ...
print(f"Overpaid: ${total / 100:.2f}")
```

**Expected:** `Overpaid: $354.00`

<details><summary>Hint 1 · where to look</summary>

Each finding has `kind` and `cents`.

</details>
<details><summary>Hint 2 · what to compare</summary>

Which kinds mean that too much money left the park? Two kinds don't.

</details>
<details><summary>Hint 3 · the nudge</summary>

`sum(... for f in findings if f["kind"] in ...)`

</details>
<details><summary>Solution</summary>

```python
total = sum(f["cents"] for f in findings
            if f["kind"] in ("wrong_amount", "duplicate", "orphan"))
```

Three wrong amounts of $64, one duplicate of $98 and one orphan of $64. A `missing` refund is money we still owe, and an `unrecorded` one was paid correctly. Adding them all up would give the director a large number that means nothing.

</details>

## Quiz

```quiz
1. An agent creates orders in a supplier's system. How do you find out what it really ordered?
- Read the agent's log of successful calls :: That is one of the two lists. It can't check itself.
+ Compare your records with the supplier's order list, in both directions :: Right. The second direction finds orders you never recorded (Part 2).
- Ask the agent to summarise its day :: It would tell you a good story.
- Wait for the invoice :: That is reconciliation too, a month late.

2. A repair job finds 400 problems of the same kind this morning, and usually finds 3. What should it do?
- Fix all 400 quickly :: If the comparison itself is broken, that is 400 new problems.
- Ignore them, since the kind is known :: The kind is known. The number is not normal.
+ Stop and call a person :: Right. A repair job needs a limit too. An unusual number is a finding of its own.
- Open 400 tickets :: Nobody reads 400 tickets.

3. What makes a repair safe to automate?
- It is easy to code :: Taking money back is easy to code as well.
- It is rare :: Rare things get less testing, not more.
+ It finishes something already decided, and running it twice changes nothing :: Right. Both halves matter (Part 3).
- A senior engineer wrote it :: The guest can't tell.

4. How often should you reconcile?
- Once, after each incident :: Then you only find the incidents you already know about.
+ On a schedule, often enough that a difference is still cheap to fix :: Right. A till is counted every evening for that reason.
- Only when a guest complains :: Guests who were paid too much rarely complain.
- Once a year, for the audit :: By then nobody remembers why.
```

## Key takeaways

> [!TAKEAWAYS]
> - **Rollback is not repair.** Someone has to count the till.
> - **Compare in both directions.** What you never recorded is only on their list.
> - **Two books can agree and both be wrong.** Three refunds matched at $128. Only the policy said $64.
> - **Finish promises. Don't take back gifts.** New decisions belong to people.
> - **Running twice must be boring.** Same key, same ticket, no surprise.

**Next:** Lab 11 · Radio Check. June found this at dawn. You would rather have known at 18:54.
