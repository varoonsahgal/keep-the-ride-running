# Lab 6 · Approved Yesterday, Changed Today

> *Marisol said yes to $180. The guest got $240.*

| | |
|---|---|
| **Time** | 60 min |
| **Level** | Basic Python |
| **You need** | Lab 5 finished, or your instructor's word: `python park.py catchup 6 WORD` |
| **You'll leave with** | Approvals that stop counting when the refund changes or the day ends |

> [!STORY] Marisol Vega · guest services supervisor
> "I approve every refund over $150. It takes me ten seconds: I look at the amount and the guest, and I press the button. Yesterday I approved $180 for a season pass. Finance says $240 went out with my name on it. I never saw $240."

> [!OVERVIEW]
> You approve a refund, change it behind Marisol's back, and then tie every yes to the exact thing she saw.
>
> New ideas: approval gate, check then use, fingerprint, expiry

## Part 1 · Go behind her back

### 1.1 · Ask for a yes {5 min}

```
python park.py run bigpass
python park.py ops
```

**You should see:** `REQ-601` is in state `awaiting_approval` for $180.00. In the Control Room, **Marisol's screen** shows the same refund with two buttons. Pip told the guest that a supervisor needs to agree.

![Marisol's screen in the Control Room with a refund of 180 dollars, a green Approve button and a red Reject button](images/shots/lab06-ask-before.webp "Marisol's screen, top right. Approve here does the same as the approve command.")

**Why:** no process is waiting. The question is a row in a table, so Marisol can take her time, and Pip can even be switched off.

> [!CONCEPT] Approval gate
> An **approval gate** is a step the agent can't pass alone. Pip may ask for a refund over $150, and only a person can release it. A good gate shows the person exactly what will happen: what, how much, to whom.

### 1.2 · Change it after the yes {6 min}

1. Click **Approve** on Marisol's screen.
2. The guest calls and wants the $60 parking added. A colleague edits the refund. Use your own operation id from `python park.py ops`.

```
python park.py amend OP-60f497 24000
```

3. Let Pip finish the work.

```
python park.py work
python park.py ledger ORD-1066
```

**You should see:** TokenBooth paid $240.00. Marisol approved $180.00.

**Why:** the starter code asks one question: is there an approval for this operation? There is. Nobody asked what it was for.

> [!CONCEPT] Check, then use
> There is a gap between the moment something is **checked** and the moment it is **used**. If the thing can change in that gap, the check is worthless. You show your passport at the desk, then hand your boarding pass to a friend. Security people call this *time of check to time of use*. With human approval the gap can be a whole day.

```quickcheck
What exactly did the starter code verify before paying?
- That Marisol approved $240.00 :: She never saw that number.
+ That an approved row exists for this operation id :: Right. The id stayed the same while the amount changed (step 1.2).
- That the guest was honest :: Nothing here looks at the guest.
```

## Part 2 · Tie the yes to what she saw

![A refund slip and an approval stamp, each with a short code made from the facts of the refund; when the amount changes the codes differ](images/diagrams/lab06-fingerprint.svg "The code is made from the exact refund. Change one fact and the codes stop matching.")

> [!CONCEPT] Fingerprint
> A **fingerprint** is a short code computed from some data. The same data always gives the same code, and the smallest change gives a very different one. Python's `hashlib.sha256` makes one. Store the fingerprint next to the yes. Later, compute it again and compare: if the two codes differ, something changed.

### 2.1 · Make the fingerprint {10 min}

Open `service/approvals.py` and add a function `fingerprint(op)`. Decide which facts Marisol's yes depends on. Put them into one text, with a separator between them, and hash it:

```python
import hashlib

hashlib.sha256(text.encode()).hexdigest()[:16]
```

Then change `ask` so it stores the fingerprint in the `approvals` table. The column is called `fingerprint`.

Look at what you stored. Save this as `mine.py` next to `park.py`:

```python
from park import world

for row in world().desk.execute("SELECT amount_cents, fingerprint FROM approvals"):
    print(tuple(row))
```

```
python park.py run bigpass
python mine.py
```

**You should see:** `18000` and a code of 16 characters. If it says `None`, `ask` doesn't store the code yet.

**Why:** choosing the facts is the real decision. Leave one out, and that one can change for free.

### 2.2 · Compare before you pay {12 min}

`check(ctx, op)` returns `"ok"`, `"pending"` or `"rejected"`. Change it so that a yes counts only when the stored fingerprint matches the refund as it is **now**. If it doesn't match, ask Marisol again.

Watch two traps:

- Don't ask twice while the same question is still open.
- A `rejected` answer for the same refund stays rejected.

**You should see:** in `python park.py check 6`, both lines about something changing after the yes turn to `PASS`.

**Why:** the comparison happens at the last moment before money moves. That closes the gap.

<details><summary>Hint 1 · where to look</summary>

`latest(ctx, op)` returns the newest approval row, or `None`. Its `fingerprint` is what Marisol saw.

</details>
<details><summary>Hint 2 · what to compare</summary>

There are two cases: the newest row is about this exact refund, or it isn't. No row at all belongs to the second case.

</details>
<details><summary>Hint 3 · the nudge</summary>

Work out one true-or-false value first: same refund or not. If not, ask and return `pending`. If yes, the row's own status is the answer.

</details>

### 2.3 · Play the scene again {6 min}

Repeat Part 1: `run bigpass`, approve, `amend` to `24000`, `work`, `ledger`.

**You should see:** nothing was paid for `ORD-1066`. Marisol's screen shows a new question, for $240.00, and her old answer for $180.00 below it.

![Marisol's screen with a new question for 240 dollars above an approved row for 180 dollars](images/shots/lab06-fixed.webp "The old yes is still on record. It no longer opens the gate.")

**Why:** Marisol keeps her ten-second job, and her name only goes on amounts she saw.

```quickcheck
Why put the guest id in the fingerprint, when the operation id already points to one refund?
- To make the code longer and safer :: Length is not what protects you.
+ Someone could change who gets the money while the id stays the same :: Right. Any fact that can change and matters to the yes belongs in the code (step 2.1).
- Because Marisol knows the guests by id :: She doesn't, and the code is not for reading.
```

## Part 3 · Let the yes run out

### 3.1 · Add an end time {7 min}

A yes from Tuesday should not pay out on Friday. `ctx.config["approval_valid_s"]` holds 28,800 seconds, which is 8 hours. The approval row has `decided_at`, in the same seconds as `ctx.clock.now()`.

When an approval is too old, treat it like a changed refund: ask again.

Test it by letting nine hours pass:

```
python park.py approve
python park.py clock 9
python park.py work
```

**You should see:** nothing is paid, and Marisol has a new question. Approve it and run `work` again: now $240.00 goes out.

**Why:** things change that no fingerprint can see. The guest may have been helped at the counter in the meantime.

> [!CONCEPT] Expiry
> An **expiry** is a time after which a permission stops working by itself. It is a safety net for everything you did not think of. A day ticket works the same way: nobody has to cancel it.

### 3.2 · Inspection {3 min}

```
python park.py check 6
python park.py check 5
```

**You should see:** `6 of 6 passed. Sticker earned.`, and check 5 is still green.

> [!PROVED]
> A yes now covers one refund, for one guest, for one amount, for one working day. Pip can't stretch it, and neither can a colleague in a hurry.

```quickcheck
An approval is 7 hours old, and the fingerprint matches. Pip was restarted twice in between. Pay?
+ Yes. It is the same refund and the yes is still valid :: Right. Restarts don't matter, because both the refund and the approval are on record.
- No. Ask again after every restart :: Marisol would drown in questions and start clicking without looking.
- No. Seven hours is too long :: The rule says eight. If that feels wrong, change the rule in `config.json`, not the code.
```

> [!ATWORK]
> In September 2026 a researcher looked at coding agents with approval prompts and described **six ways** that what runs can differ from what was approved, among them a changed argument, an expired moment and a different tool. The draft calls it *approval laundering*. Its defence looks like yours: a token bound to the agent, the tool, the arguments, the scope and an expiry. It also shows a limit: a token can't see what a script does once it runs. ([Draft paper](https://arxiv.org/abs/2609.38983))

## On your own

### Pick a challenge, then take the quiz {11 min}

### Challenge A · Think: does she need to be asked again?

Marisol approved $180.00 for `ORD-1066` an hour ago. For each change, decide: pay, or ask again?

1. The amount drops to $120.00.
2. The guest corrects a spelling mistake in their name.
3. Pip moves from release 1.4 to release 1.5.
4. The guest asks for the money on a different wallet.

<details><summary>Hint 1 · where to look</summary>

Go back to what Marisol looks at in her ten seconds.

</details>
<details><summary>Hint 2 · what to compare</summary>

Would she have answered differently if she had known?

</details>
<details><summary>Hint 3 · the nudge</summary>

One of these is under $150. Look at the first line of `check`.

</details>
<details><summary>Solution</summary>

1. **Pay.** $120.00 is under the limit and needs no approval at all.
2. **Pay.** Her decision did not depend on the spelling. If your fingerprint includes the name, it will ask, and people learn to click without reading.
3. **Pay.** She approved a refund, not a version of the software. The amount was fixed before the change.
4. **Ask again.** Who receives the money is the heart of the decision. This is also what a thief would change.

Too few facts in the fingerprint, and changes slip through. Too many, and Marisol is asked so often that her yes means nothing.

</details>

### Challenge B · Build: less is fine

Marisol says: "If the amount goes *down*, don't bother me." Change your code so that a lower amount is covered by the old yes, and a higher amount is not. Every line of `check 6` must stay green.

**Expected:** after her yes to $180.00, `amend` to `16000` pays $160.00 without a new question. `amend` to `24000` still asks.

<details><summary>Hint 1 · where to look</summary>

A hash can tell you "same" or "different". It can't tell you "less".

</details>
<details><summary>Hint 2 · what to compare</summary>

The approval row also has a plain `amount_cents` column.

</details>
<details><summary>Hint 3 · the nudge</summary>

Take one fact out of the fingerprint and check it by hand.

</details>
<details><summary>Solution</summary>

Take `amount_cents` out of the fingerprint text, then compare it in `check`:

```python
same = (row is not None and row["fingerprint"] == fingerprint(op)
        and op["amount_cents"] <= row["amount_cents"])
```

Use a fingerprint for facts that must be **equal**. Use a plain comparison for facts that have a **limit**. Many good approvals have a limit in them: up to this amount, up to this many emails, only in this folder.

</details>

## Quiz

```quiz
1. Refunds over $150 need a yes. An agent sends one guest $240 as two refunds of $120. Nobody was asked, and every fingerprint check passed. What was missing?
- A longer fingerprint :: A fingerprint protects a yes. Here nobody asked for one.
- A shorter expiry :: There was no approval to expire.
+ A limit on the total per guest or order, not on each refund :: Right. The gate looks at one refund at a time. Anything that can split the work can walk under it.
- A second approver :: The first one was never asked.

2. Where should the comparison of fingerprints happen?
- In the prompt, so the model checks it :: The model is the one you are checking.
- When the approval is given :: At that moment they always match.
+ In code, right before the action :: Right. The smaller the gap between check and use, the less can change in it (step 2.2).
- In a report the next morning :: The money is gone by then.

3. Marisol gets 300 approval requests a day and approves all of them. What is the best fix?
- Add a second approver :: Now two people click without reading.
- Remove approvals :: Then the large ones go out unseen as well.
+ Ask only for actions that are big or hard to undo, and let rules handle the rest :: Right. A yes is worth something when the person has time to look.
- Make the button bigger :: It would speed up the wrong thing.

4. What does an expiry protect you from?
+ Changes that nobody recorded :: Right. The fingerprint covers what you listed. Time covers the rest (step 3.1).
- Slow approvers :: They can answer whenever they like. The clock starts at their yes.
- Double payments :: The idempotency key does that.
- Restarts :: The stored record does that.
```

## Key takeaways

> [!TAKEAWAYS]
> - **A yes covers what the person saw.** Nothing more.
> - **Check at the last moment.** The gap between check and use is where things change.
> - **Fingerprint the facts that matter.** Who, what, how much. Not the spelling.
> - **Let permissions run out.** Expiry catches what you forgot.
> - **Protect the approver's attention.** Too many questions make every yes worthless.

**Next:** Lab 7 · The Note That Gives Orders. People can now trust the approval. Can Pip trust what it reads?
