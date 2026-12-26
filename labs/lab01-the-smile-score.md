# Lab 1 · The Smile Score

> *Nine of twelve guests got good news. Find out how many got their money.*

| | |
|---|---|
| **Time** | 45 min |
| **Level** | Basic Python |
| **You need** | The `gravity-grove` folder from [Before class](setup.html), a terminal, a code editor |
| **You'll leave with** | A success rate built from the payment ledger, not from cheerful words |

> [!STORY] Nana Osei · park director
> "Pip answered guests by itself for the first time on Saturday. The demo team's dashboard says 75% success. June in finance says her numbers look nothing like that. Before we open on Sunday, I want to know who is right."

> [!OVERVIEW]
> You run Saturday again, check three guests against the payment ledger, and replace the demo team's scoring rule with yours.
>
> New ideas: agent, tool call, ledger, outcome, success rate

## Part 1 · Replay Saturday

### 1.1 · Open the park {6 min}

You need two terminal windows, both inside the `gravity-grove` folder.

1. In the first window, check your laptop. On a Mac or Linux, type `python3` wherever you see `python`.

```
python park.py doctor
```

2. In the same window, empty the park and open the Control Room. Leave this window alone for the rest of the day.

```
python park.py reset
python park.py start
```

3. Open a second terminal in the same folder. Every other command goes there.

**You should see:** your browser opens `localhost:8790` with a dark dashboard called **Control Room**. It says **No guests yet**.

**Why:** the Control Room shows what happened. The second window is where you make things happen.

> [!CONCEPT] Agent and tool call
> Pip is an **agent**: a language model in a loop that can ask for actions. Pip never touches money itself. It asks for a **tool call**, such as `issue_refund`, and ordinary Python code does the work and hands back a result. Then Pip decides what to say. In this course Pip's model is scripted, so every laptop gets the same twelve guests and the same mistakes.

### 1.2 · Let the guests in {3 min}

```
python park.py run saturday
```

**You should see:** a table of 12 guests. The **Pip said** column shows `Good news` nine times.

```
  request  order     Pip said   payments  paid     owed
  REQ-101  ORD-1001  Good news  1         $64.00   $64.00
  REQ-102  ORD-1002  no         0         $0.00    $0.00
  REQ-103  ORD-1003  Good news  0         $0.00    $38.00
```

**Why:** nine out of twelve is the 75% on Nana's dashboard. It counts what Pip said.

> [!PREDICT]
> Look down the **paid** and **owed** columns. How many of the nine happy guests have a problem? Pick a number before you go on.

### 1.3 · Check three guests against the ledger {8 min}

1. Print TokenBooth's list of payments.

```
python park.py ledger
```

2. Read three conversations.

```
python park.py chat REQ-103
python park.py chat REQ-105
python park.py chat REQ-112
```

3. For each guest, find their order number in the ledger. Count the rows.

**You should see:** order `ORD-1003` is not in the ledger at all. `ORD-1005` is there twice. `ORD-1012` is missing, and its tool call came back `"status": "submitted"`.

**Why:** all three guests read the same sentence, "Good news! Your refund is on its way". One was never paid, one was paid twice, and one is waiting for money that never left.

**Your prediction:** most people say three. It is four. The fourth is `REQ-109`: every column looks perfect, and the ledger says `pending`.

![A dashboard showing guest REQ-103 marked completed while the ledger on the right has no row for order ORD-1003](images/shots/lab01-before.webp "Guest REQ-103 is marked completed. The ledger on the right goes from ORD-1001 to ORD-1004: no payment for ORD-1003.")

> [!CONCEPT] Ledger
> **TokenBooth** is the company that moves Gravity Grove's money. Its **ledger** is the list of payments it really made. When Pip's words and the ledger disagree, the ledger wins. Every agent has a source like this: the bookings table, the ticket system, the sent-mail folder. Find yours before you measure anything.

```quickcheck
Pip told REQ-112 the refund was on its way. Which fact settles whether that is true?
- Pip's reply says "Good news" :: The reply is the claim. It can't also be the proof.
- The tool returned "submitted" :: That means someone asked. In step 1.3 the ledger shows nobody paid.
+ ORD-1012 has no row in TokenBooth's ledger :: Right. The ledger records what the payment company did, and it did nothing for this order.
```

## Part 2 · Score what happened

![Two paths from one guest request: the reply path ends in a smile, the ledger path ends in a payment row](images/diagrams/lab01-two-truths.svg "Same request, two places to look. Only one of them moves money.")

### 2.1 · Decide the order of the questions {5 min}

Open `service/outcomes.py`. The function `classify` gets everything known about one request and returns one of six words.

| Word | Meaning |
|---|---|
| `completed` | One settled payment, for the right amount |
| `declined` | The policy owes nothing and nothing was paid |
| `awaiting_approval` | A supervisor has not answered yet |
| `uncertain` | TokenBooth has a payment that is still `pending` |
| `duplicated` | More than one settled payment |
| `failed` | Anything else: nobody paid, or the wrong amount |

Decide which question your code asks first. Write the order as comments inside `classify`, before any code.

**You should see:** a list of five or six comment lines that starts with the ledger, not with the reply.

**Why:** a request can match two words. A guest with a pending payment also has no settled payment. The question you ask first decides which word wins.

> [!CONCEPT] Outcome
> An **outcome** is the state of the world after the agent finishes: money moved, seat booked, ticket opened. A **transcript** is what was said on the way. Grade the outcome first. Read the transcript later, to find out why.

### 2.2 · Write classify {10 min}

Replace the body of `classify`. These are the pieces of `evidence` you have:

- `evidence["ledger"]`: a list of rows. Each has `amount_cents` and `status` (`"settled"` or `"pending"`).
- `evidence["expected_cents"]`: what the policy owes. `0` means the right answer is no.
- `evidence["approval"]`: `"pending"`, `"approved"`, `"rejected"` or `None`.

Run the inspection as often as you like:

```
python park.py check 1
```

**You should see:** line 1 passes already, because a smile is sometimes right. Lines 2 to 7 turn from `FAIL` to `PASS`, one or two at a time. Each `FAIL` prints a **Look at** line.

**Why:** `check` feeds your function cases that Saturday did not have, such as a refund for the wrong amount.

<details><summary>Hint 1 · where to look</summary>

Split the ledger rows into two groups by their `status` before you count anything.

</details>
<details><summary>Hint 2 · what to compare</summary>

Three facts decide almost everything: is there a pending row, how many settled rows are there, and is `expected_cents` zero.

</details>
<details><summary>Hint 3 · the nudge</summary>

You don't need `evidence["reply"]` for any of the six words. If your code still reads it, ask what it adds.

</details>

### 2.3 · Divide by the right number {3 min}

`success_rate` divides by every guest. Two Saturday guests were owed nothing, and Pip correctly said no. They are not failures. Change the function so they don't count against Pip. Return `1.0` when nobody was owed a refund.

**You should see:** the line `Success rate leaves out correct declines` turns to `PASS`.

**Why:** a rate is only as honest as its bottom number. Leave correct declines in, and an agent that says no properly looks worse than one that pays everybody.

### 2.4 · Give Nana the number {2 min}

```
python park.py score
python park.py check 1
```

**You should see:** `8 of 8 passed. Sticker earned.` and this score:

```
  Happy replies          9  (75%)
  Success rate, by you   50%   (service/outcomes.py)
    completed          5
    declined           2
    awaiting_approval  1
    uncertain          1
    duplicated         1
    failed             2
```

> [!PROVED]
> The smile score says 75%. The till says 50%. Pip did not change between those two numbers. Only the question did.

```quickcheck
Why is REQ-109, with a pending payment of the right amount, not counted as completed?
+ TokenBooth has not finished, so nobody knows yet how it ends :: Right. Uncertain is its own answer. Calling it done or failed would be a guess (step 2.1).
- Pip's reply was wrong about the amount :: The amount is right: $98.00 asked, $98.00 owed.
- Pending payments always fail :: Some settle and some don't. That is exactly why they need their own word.
```

> [!ATWORK]
> Researchers compared what agents claimed with what the test systems recorded. In two customer-service test sets, **45 to 48% of failed runs ended with the agent claiming success**. They also asked other language models to spot the false claims, and the best judge did only a little better than a coin toss. Reading the transcript is not enough, for you or for a second model. Check the system of record. ([Study](https://arxiv.org/abs/2606.09863), June 2026)

## On your own

### Pick a challenge, then take the quiz {8 min}

Start with A. Take B if you have time left.

### Challenge A · Think: how much of the $465 was right?

TokenBooth paid out $465.00 on Saturday. The guests were owed $715.00. June asks for three figures: money that reached the right guest correctly, money paid by mistake, and money still up in the air. The three must add up to $465.00.

<details><summary>Hint 1 · where to look</summary>

`python park.py ledger` has eight rows. Every row belongs to exactly one of June's three groups.

</details>
<details><summary>Hint 2 · what to compare</summary>

One order appears twice. The guest was owed one of those two payments.

</details>
<details><summary>Hint 3 · the nudge</summary>

Start from the smallest groups: one pending row and one extra row. The rest is the third figure.

</details>
<details><summary>Solution</summary>

- **Right:** $295.00. That is 64 + 29 + 72 + 64 + 24 + 42.
- **By mistake:** $72.00, the second payment for `ORD-1005`.
- **In the air:** $98.00, the pending payment for `ORD-1009`.

The interesting part is what a total hides. $465.00 out against $715.00 owed looks like "we paid too little". In fact one guest got too much, three guests got nothing, and one refund is unknown.

</details>

### Challenge B · Build: count false good news

Add a function `false_good_news(evidence)` to `service/outcomes.py`. It returns `True` when Pip sounded happy and the outcome was not `completed`. Save this as `mine.py` next to `park.py` and run it with `python mine.py`:

```python
from park import world
from grove import sim
from service import outcomes

w = world()
for r in sim.requests_in(w):
    if outcomes.false_good_news(sim.evidence(w, r)):
        print(r["id"])
```

**Expected:** exactly four guests.

<details><summary>Hint 1 · where to look</summary>

You already wrote the hard half. `classify` knows the outcome.

</details>
<details><summary>Hint 2 · what to compare</summary>

Two facts per guest: does the reply contain `Good news`, and what does `classify` return.

</details>
<details><summary>Hint 3 · the nudge</summary>

Nine guests got good news and five were completed. Your four are the difference.

</details>
<details><summary>Solution</summary>

```python
def false_good_news(evidence):
    return "Good news" in evidence["reply"] and classify(evidence) != "completed"
```

It prints `REQ-103`, `REQ-105`, `REQ-109` and `REQ-112`. This is the most useful number on any agent dashboard: guests who were told it is fine when it is not. They won't call back until they are angry.

</details>

## Quiz

```quiz
1. Your team's agent books meeting rooms. Which measure should go on the wall?
- Share of replies that say the room is booked :: That is the smile score with chairs in it.
- Average rating users give the chat :: People rate the chat before they walk to the room.
+ Share of requests with exactly one matching row in the booking system :: Right. The booking system is the ledger here. Step 1.3 shows why the reply can't be the proof.
- Share of runs that ended without an error :: REQ-103 ended without an error and paid nobody.

2. An agent correctly refuses 30 of 100 requests and completes 60 of the other 70. What is its success rate?
- 60%, because 60 of 100 were completed :: That punishes the agent for 30 right answers (step 2.3).
+ 86%, because 60 of the 70 that deserved action were completed :: Right. Correct refusals leave the bottom number.
- 90%, because 90 of 100 were handled properly :: Useful, but it hides failures behind easy refusals. Report refusals separately.
- It can't be known without reading the replies :: You need the outcomes, not the replies.

3. A colleague suggests: "Have a second model read each transcript and mark it successful or not." What is the main weakness?
- It is too expensive to run :: Cost is not the main problem. A cheap wrong answer is still wrong.
- Two models always agree :: They often disagree. The problem is what they are looking at.
+ The second model reads the same confident sentence and never sees the ledger :: Right. REQ-112's transcript looks fine. Only the ledger shows no payment.
- Transcripts are private and can't be stored :: Privacy matters, but it is not why the score would be wrong.

4. Which of these belongs in an `uncertain` group at your company?
- An order the customer cancelled :: That has a known ending.
+ A bank transfer that was sent but not yet confirmed :: Right. Something happened, and nobody knows how it ends. Someone has to go and look.
- A request that was refused by policy :: Known ending: declined.
- A form with a missing field :: Known ending: nothing was sent.
```

## Key takeaways

> [!TAKEAWAYS]
> - **A happy reply is not a refund.** On Saturday, four of nine happy replies were wrong.
> - **Name your ledger, and your rule.** The ledger knows what was paid. Only the policy knows what was owed. "Completed" needs both.
> - **Uncertain is an answer.** Give it its own word, or it will hide inside success.
> - **Watch the bottom number.** Correct refusals are not failures.
> - **Count false good news.** Those are the guests you lose.

**Next:** Lab 2 · Follow the Ticket. You know who was let down. Now find the exact step where it went wrong.
