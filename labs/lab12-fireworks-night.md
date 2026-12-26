# Lab 12 · Fireworks Night

> *Full park. Three things are wrong. Nobody will tell you which.*

| | |
|---|---|
| **Time** | 90 min |
| **Level** | Everything you built in three days |
| **You need** | Labs 1 to 11 finished, or your instructor's word: `python park.py catchup 12 WORD` |
| **You'll leave with** | An incident contained, diagnosed, repaired and scored |

> [!STORY] Nana Osei · park director
> "Eleven thousand people are looking at the sky, and my phone says some of them were refunded twice. I don't need to know whose fault it is. I need to know three things: has it stopped, how many guests, and what are you doing for them. You have the radio."

> [!OVERVIEW]
> This one is unguided. You get a map of five moves, the commands, and a scorecard. Your callsign decides what is broken, so your neighbour has a different night.
>
> New ideas: containment, evidence, incident note

![Five moves in a circle around a ferris wheel: stop, keep, find, fix and prove, repair and report](images/diagrams/lab12-five-moves.svg "Stop the damage first. Understand it second.")

**How you win:** 80 points or more, no guest still owed money, and a person looking at everyone who got too much.

| Points | For |
|---|---|
| 30 | Every guest has the right money, or a person is on it |
| 25 | You stopped refunds **before** letting more guests in, and wave 2 went right |
| 20 | You named the three causes. A wrong guess costs 3. Keep the request that proves each one for the review |
| 15 | Release, policy and the refund switch are back to normal |
| 10 | Your note to the director has the right number |

## Part 1 · Stop and look

### 1.1 · Take the radio {5 min}

Type your callsign at the top of this page: your initials plus two digits, for example `RD07`. Then start the night with it.

```
python park.py gameday XX00
```

Open the Control Room next to your terminal. If it is closed, run `python park.py start` in your first window.

**You should see:** `wave 1 is over`, the number of guests who are owed a refund, and the number who were paid too much.

**Why:** wave 1 has already happened, as in real life. Forty more guests are waiting. They come in only when you type `wave2`, so you're not racing a clock.

### 1.2 · Contain it {3 min}

> [!CONCEPT] Containment
> **Containment** is stopping the damage before you understand it. If the kitchen tap is flooding the floor, you turn off the water first and look for the broken pipe second. A good containment move is small, quick and easy to undo.

You built the right tool for this on Day 2. Use it now.

**You should see:** the button at the top of the Control Room says **REFUNDS STOPPED**.

**Why:** every minute of diagnosis with refunds running can cost another guest. Pip still answers questions in the meantime.

### 1.3 · Keep the evidence {7 min}

Copy the `data` folder before you change anything. On macOS or Linux:

```
cp -R data evidence
```

In PowerShell on Windows:

```
Copy-Item -Recurse data evidence
```

Then get an idea of the size:

```
python park.py score
python park.py ops
python park.py ledger
```

Write down three numbers: guests, money out, money owed.

**You should see:** a night that is clearly wrong. Depending on your callsign, guests were paid twice, paid the wrong amount, or not paid at all.

**Why:** repairs change the data. An hour from now, somebody will ask what it looked like at the start.

```quickcheck
Why switch refunds off before you know the cause?
- Because the cause doesn't matter :: It matters a lot, in about ten minutes.
+ Because the damage grows while you read, and the switch is easy to undo :: Right. Small, quick and easy to undo (step 1.2).
- Because it repairs the wrong payments :: It repairs nothing. It stops new ones.
```

## Part 2 · Find the three causes

### 2.1 · Follow the money, one guest at a time {25 min}

Pick **one** guest from each kind of problem. Read their conversation, their trace and their ledger rows, and find the first step that went wrong. When you can prove a cause, name it:

```
python park.py diagnose REQ-G04 name_of_cause
```

Three of these six are true tonight:

| Name | What it means |
|---|---|
| `expired_key` | TokenBooth no longer accepts the key we use |
| `receipt_changed` | TokenBooth's receipts have a new shape that our code can't read |
| `slow_payments` | TokenBooth answers, but later than we are willing to wait |
| `double_delivery` | Our message queue handed us the same guest twice |
| `old_policy` | Pip is reading a refund policy that is out of date |
| `bad_release` | The wrong release of Pip is live |

**Places to look**

| Question | Command |
|---|---|
| What did the guest and Pip say? | `python park.py chat REQ-...` |
| Which step went wrong first? | `python park.py trace REQ-...` |
| What did TokenBooth do? | `python park.py ledger ORD-...` |
| What did we write down? | `python park.py ops` |
| Which release is live? | `python park.py release` |
| Which policy is on the shelf? | `python park.py policy` |

**You should see:** `Noted: ...` for each cause you name. It doesn't say whether you're right.

**Why:** one is loud and two are quiet. The loud one fills the screen and hides the others. When you've found it, ask: does this explain **every** wrong payment?

<details><summary>Hint 1 · where to look</summary>

Take a guest who got too much, and one with no confirmed refund. They probably have different causes.

</details>
<details><summary>Hint 2 · what to compare</summary>

Put a bad guest next to a good one with the same kind of ticket. Read the two traces line by line until they differ.

</details>
<details><summary>Hint 3 · the nudge</summary>

There are three questions for the quiet causes. Is the request id in the operations list one you have seen before? Which version does `read_policy` answer with? Which model name is in the trace?

</details>

```quickcheck
You found a cause that explains 27 of 40 bad cases. What now?
- Fix it and see whether the rest goes away :: Fixing first changes the evidence for the other 13.
+ Look at one of the 13 it doesn't explain :: Right. The cases that don't fit point to the next cause (step 2.1).
- Call it the root cause and write the note :: A cause that explains two thirds is one cause of several.
```

## Part 3 · Fix, then prove it

### 3.1 · Fix the causes {14 min}

Two kinds of fix are waiting for you. Some causes need a **command**: `python park.py help` lists everything on the desk. Some need a **change in your own code or in `service/config.json`**.

Refunds stay off while you work.

**You should see:** `python park.py check 3`, `check 4` and `check 5` still green after your change.

**Why:** a fix made in a hurry breaks old promises. Your inspections from the last three days are your safety net.

<details><summary>Hint 1 · where to look</summary>

Ask who owns the thing that is wrong. A setting on the desk needs a command. The way we read, wait or recognise a guest is in `service/`.

</details>
<details><summary>Hint 2 · what to compare</summary>

- Receipts: put the receipt in the trace next to the fields your `payments.py` reads.
- Waiting: compare how long TokenBooth takes with how long we wait, and with the time one whole conversation may take.
- Guests delivered twice: compare the two request ids.

</details>
<details><summary>Hint 3 · the nudge</summary>

Handle the new situation and keep the old one working. TokenBooth may change back, and most guests are delivered once.

</details>

### 3.2 · Open up again and prove it {8 min}

Look at `ops` before you open the gates. You have two ways to finish wave 1:

- `python park.py work` continues every open operation, with the amount that is **stored**.
- `python park.py replay short` throws away the stored operation of each guest who got no money, and puts the message back in the queue. The next `work` asks Pip again.

You need both. Which goes first? Ask who decided the stored amounts, and when.

1. Run `python park.py switch issue_refund on`.
2. Finish wave 1, in the order you chose. End with `work`.
3. Let the next forty in: `python park.py wave2`.

**You should see:** `Wave 2: 40 of 40 guests right`.

**Why:** forty clean guests are strong evidence, not proof. A fault that hits one guest in fifty would slip past them 45% of the time. If the number is lower, switch refunds off again. A cause is still open. Wave 2 comes only once, so those points may be gone, but you can still pass: fix the cause, then go on with Part 4.

```quickcheck
After the fix, wave 2 is 34 of 40. What is your first move?
- Write the incident note, since most guests are fine :: Six guests aren't, and more are coming.
- Repair the six by hand :: You would be mopping with the tap open.
+ Switch refunds off again, then trace one of the six :: Right. Same five moves, second round (Part 1).
```

## Part 4 · Repair and report

### 4.1 · Count the till {8 min}

```
python park.py books
python park.py books --repair
```

**You should see:** after a second `--repair`, only lines with `ticket` are left. No lines at all means that our records and the ledger agree. It doesn't mean that everyone was paid. A guest whom Pip turned away by mistake has no operation and no payment, so `books` can't see them. `submit` can.

**Why:** your fix protects new guests. The ones from wave 1 still need their money put right, or a person who decides.

### 4.2 · Tell the director {7 min}

> [!CONCEPT] Incident note
> An **incident note** tells someone who wasn't there what happened to people, how many, and what is being done. It comes before the technical story. A good one can be read in ten seconds on a phone, and it contains no guesses.

Count how many **guests from wave 1** were paid too much. In `books`, count the different **orders** marked `wrong_amount` or `duplicate`. One order can have several lines. Wave 1 is `REQ-G01` to `REQ-G40`, and `ops` shows which request belongs to an order.

```
python park.py incident --overpaid 0 --summary "What happened to guests, since when, and what we did."
python park.py submit
```

Put your number in place of the `0`, and write your own summary of at least 40 characters.

**You should see:** your scorecard. `PASSED` needs 80 points and nobody left alone: no guest is still owed money, and a person looks at everyone who got too much. You can improve things and submit again.

![The Control Room on Fireworks Night with refunds stopped and a list of guests](images/shots/lab12-stopped.webp "One example night after the first move. Yours will look different.")

> [!PROVED]
> You took a system you didn't break, with several things wrong at once, and brought it back with the record to prove it. Most people do this for the first time at three in the morning, with real money.

```quickcheck
Which sentence belongs in the note to Nana?
- "Pip hallucinated because the model is unreliable." :: That is a guess and a blame, and it tells her nothing about guests.
- "Receipt parsing failed on schema v2, see commit." :: True, and written for somebody else.
+ "Ten guests got too much between 18:00 and 18:20. Refunds are safe again, and a person is calling each of them." :: Right. People, number, time, state, next step (step 4.2).
```

> [!ATWORK]
> Google's site reliability teams write a **blameless** review after each serious incident: what happened, what made it possible, what will change. Nobody gets named as the cause. It isn't politeness. People who fear blame hide the details you need most. Agents make this harder, because "the model did it" sounds like an answer. It never is. Ask what allowed the model to do it. ([SRE book](https://sre.google/sre-book/postmortem-culture/))

## On your own

### Pick a challenge, then take the quiz {13 min}

### Challenge A · Think: the review

Take your loudest cause and answer three questions, one sentence each.

1. What would have shown it to you **before** a guest did?
2. Which file that you wrote in Labs 1 to 11 made the damage smaller tonight?
3. What single change would make this impossible, or at least boring?

<details><summary>Hint 1 · where to look</summary>

For the first question, look at your alert rules. For the second, look at the list of files you wrote.

</details>
<details><summary>Hint 2 · what to compare</summary>

"We will be more careful" and "the suite has a new case". Which of the two still works in six months?

</details>
<details><summary>Hint 3 · the nudge</summary>

A good answer to the third question is something a computer does without being reminded.

</details>
<details><summary>Solution</summary>

There are several good answers. Yours should pass this test: each sentence names a **thing** and not an attitude.

- Weak: "We should watch payments more closely."
- Strong: "An alert on unconfirmed refunds would have paged after four minutes."
- Weak: "Test releases better."
- Strong: "`release` refuses to go live unless the gate says promote."

Save yours. In the last session of the day you turn them into your list for Monday.

</details>

### Challenge B · Build: another night

Start again with a different callsign. Change the digits until the first screen looks different from yours. Aim for a passing score in 10 minutes.

<details><summary>Hint 1 · where to look</summary>

Your code fixes from tonight are still in place. The commands you ran are not: each night starts with its own settings.

</details>
<details><summary>Hint 2 · what to compare</summary>

Which of the six causes did you not meet last time?

</details>
<details><summary>Hint 3 · the nudge</summary>

Stop first. It's easy to forget when you feel sure.

</details>
<details><summary>Solution</summary>

There's no single solution, because each callsign is different. Two things to notice:

- If the new night has a loud cause that you fixed in code, it no longer hurts anyone. That is what a real fix looks like.
- You were probably twice as fast. The five moves didn't change. You did.

</details>

## Quiz

```quiz
1. An agent is sending wrong emails to customers right now. What is the first move?
- Find the bug :: Every minute of searching sends more emails.
+ Switch off sending, and keep the rest running :: Right. Stop the damage with the smallest move that works (Part 1).
- Tell the customers :: Soon. First make sure there won't be a second wrong email.
- Restart the agent :: It would come back and carry on.

2. Why copy the data before you repair anything?
- In case the disk is full :: A copy would make that worse.
+ Repairs overwrite the traces of what happened, and you'll be asked about them :: Right. Evidence first (step 1.3).
- To train a better model :: Perhaps one day. Not tonight.
- Because the law always demands it :: Sometimes it does. The practical reason is enough.

3. You found and fixed one cause. The numbers are better but not good. What does that suggest?
- The fix needs time to work :: Code doesn't warm up.
- The numbers are wrong :: Check them, but don't start there.
+ There is a second cause that the first one was hiding :: Right. Look at a case your cause doesn't explain (step 2.1).
- It is good enough for tonight :: Ask the guests who are left.

4. When is an incident over?
- When the fix is live :: New guests are safe. The earlier ones aren't.
- When the alert goes quiet :: Alerts go quiet for many reasons.
- When the director stops calling :: Tempting.
+ When the fix is proven on new guests, every harmed guest is repaired or has a person, and the next one is harder to cause :: Right. That is all five moves.
```

## Key takeaways

> [!TAKEAWAYS]
> - **A rollback doesn't clean what the bad release wrote.** Refunds stored by 1.5 keep the amounts of 1.5. Ask again before you resume.
> - **The loud cause hides the quiet ones.** Keep asking what it doesn't explain.
> - **Prove the fix on new guests.** "It should work now" isn't proof.
> - **Count people, not errors.** Say how many, since when, and what happens next.
> - **"The model did it" is never the end.** Ask what allowed it.

**Next:** the incident review. Bring your three sentences from Challenge A. Then collect your [Ride Operator's Licence](licence.html).
