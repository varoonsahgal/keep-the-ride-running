# Lab 8 · The Runaway Queue

> *Pip isn't broken. It is waiting, very politely, for ever.*

| | |
|---|---|
| **Time** | 60 min |
| **Level** | Basic Python |
| **You need** | Lab 7 finished, or your instructor's word: `python park.py catchup 8 WORD` |
| **You'll leave with** | A rush hour where the slowest guests wait 27 seconds, down from 225 |

> [!STORY] Marisol Vega · guest services supervisor
> "It is Saturday, there is a queue around the fountain, and the ride board is slow. Pip keeps asking it whether Log Jam is open. The board keeps saying *checking*. So Pip asks again. Meanwhile fifty people who only want a normal refund are standing in the sun."

> [!OVERVIEW]
> You play a rush hour, find out why adding workers makes it worse, and give every conversation a budget.
>
> New ideas: slow end (p95), queue, run budget, load shedding, handover

## Part 1 · Feel the queue

### 1.1 · Open the gates {5 min}

```
python park.py rush
```

Look at the Control Room as well. A chart has appeared, with one bar for each of the 60 guests.

**You should see:** 56 guests solved. The typical guest took 74.7 seconds, and the slow end is 225.1 seconds.

![A bar chart of 60 guests: short green bars at first, then a wall of tall red bars while the ride board is slow](images/shots/lab08-before.webp "Each bar is one guest. The shaded part is when the ride board was slow. The bars stay tall long after some guests with no ride question arrive.")

> [!CONCEPT] The slow end: p95
> Sort all guests by how long they took. **p50** is the middle one, the typical guest. **p95** is the guest near the end, with 95% faster and 5% slower. Averages hide pain: nine guests at 5 seconds and one at 200 gives an average of 24.5, and nobody waited 24.5. Watch the slow end, because those are the people who complain.

### 1.2 · Find the guest who holds the line {6 min}

```
python park.py chat REQ-814
```

**You should see:** `ride_status` called over and over, each time with the answer `"checking"`.

**Why:** every call works. No error, no timeout, no red span. Pip does what a careful person would do, and never asks whether it is still worth it. After 40 calls the loop gave up with "Sorry, something went wrong." Four guests ended like this.

> [!PREDICT]
> There are 3 workers, which means 3 conversations at a time. Someone suggests 40. What happens to the slow end, and to the cost?

### 1.3 · Add workers {6 min}

In `service/config.json`, change `"workers": 3` to `"workers": 40`. Run `python park.py rush` again. The table shows your last run next to this one.

**You should see:** the typical guest is now fast, at 5.6 seconds. The slow end is still 212.5 seconds. Tool calls rise from 389 to 532, and the cost from 51.8 to 69.4 cents.

**Why:** more workers let normal guests walk past the stuck ones. They also let more stuck ones run at once, and each of those costs money until it ends.

Set `workers` back to `3`.

> [!CONCEPT] Queue
> A **queue** forms when work arrives faster than it is finished. Think of supermarket tills. One customer who never finishes paying blocks a till. Open more tills, and the others get past, but that customer is still standing there. You need a rule for when to help them somewhere else.

```quickcheck
Why did 40 workers not fix the slow end?
- The model was too slow to serve 40 conversations :: The typical guest got faster, so the model kept up.
+ The stuck conversations themselves still take minutes, however many workers there are :: Right. More workers help the others get past. They don't make a stuck conversation end (step 1.3).
- The ride board refused 40 connections :: It answered every time: "checking".
```

## Part 2 · Give each conversation a budget

![Three workers shown twice: without a budget long red bars block each worker, with a budget the bars are cut short and normal guests get through](images/diagrams/lab08-queue.svg "A sketch of the same rush. A stuck guest costs the guest, and everybody behind them.")

> [!CONCEPT] Run budget
> A **run budget** is the most a single conversation may use: tool calls, seconds, money. The code checks it before every step. An ordinary program ends by itself. An agent chooses its next step, so it can always choose one more. Someone else has to hold the purse.

### 2.1 · Check the budget {12 min}

Open `service/limits.py`. `Budget.check(run)` is called before every step. Return a short reason to stop, or `None` to carry on. `run` has `tool_calls` and `cost_cents` so far. `self.started` is when the conversation began.

The three limits come from `self.ctx.config`:

- `max_tool_calls`
- `run_deadline_s`
- `max_cost_cents`

A limit of `None` means no limit.

**You should see:** `Each limit works on its own` turns to `PASS` in `python park.py check 8`. The other red lines stay red, because every limit is still switched off.

**Why:** three limits catch three kinds of trouble: a loop, a slow system, and an expensive model.

<details><summary>Hint 1 · where to look</summary>

When a budget runs out, `service/desk.py` opens a ticket with your reason in it. Write it for the person who reads that ticket.

</details>
<details><summary>Hint 2 · what to compare</summary>

Think about the moment the limit is reached. With a limit of 3 and 3 calls made, may there be a fourth?

</details>
<details><summary>Hint 3 · the nudge</summary>

Three `if` lines, each with two parts: the limit is set, and it has been reached.

</details>

### 2.2 · Choose the numbers {10 min}

Now set the three limits in `service/config.json`. Replace each `null` with a number. Three facts to start from:

- A normal refund makes 3 tool calls and takes 5.6 seconds. A guest who also asks about a ride makes 4.
- The budget is checked before **every** step. The final reply to the guest is a step too.
- The whole night cost 51.8 cents for 60 guests, a little under 1 cent each.

Run `python park.py rush` after each change. Aim for at least 45 guests solved and a slow end under 60 seconds.

**You should see:** with good numbers, about 46 guests solved, 14 handed to a person, and a slow end under 30 seconds.

**Why:** too loose, and one guest blocks the line. Too tight, and Pip gives up on people it could have helped. With a limit of 3 calls, 36 guests were paid and then told that a person would take over. That person might pay them again.

![The same chart after the fix: all bars are short, fourteen of them yellow](images/shots/lab08-after.webp "Yellow means handed to a person. Look at the scale on the left: 60 seconds, not 271.")

```quickcheck
You set max_tool_calls to 2 and the slow end drops to 5.7 seconds. Is that a good result?
- Yes, it is the fastest night so far :: Look at the solved column.
+ No. Pip was stopped before it could pay anyone :: Right. All 60 guests went to a person. A speed number means nothing without the number of guests solved (step 2.2).
- Yes, because it is also the cheapest :: It costs 12 cents to help nobody.
```

## Part 3 · Mind the door

### 3.1 · Decide who still gets in {6 min}

A guest who has already waited too long is better off with a person now than with Pip later. `admit(ctx, waited_s)` returns `True` to let the guest in, or `False` to hand them over at once. Use `max_wait_s` from the config, where `None` means everyone gets in.

Set `max_wait_s` to `30`. For this test use 7 tool calls, 25 seconds and 1.0 cent, so that your numbers match ours. To see the door work, set `workers` to `1` and run `rush`. Then set it back to `3`.

**You should see:** with one worker, 26 guests are handed over in place of 14, and the slow end stays under a minute.

**Why:** with too few workers, some guests can't be served in time. The door makes that choice early and openly, so nobody finds out after ten minutes.

> [!CONCEPT] Load shedding and handover
> **Load shedding** means turning some work away early so the rest can be done well. A ride operator closes the line at 5:45 so that everyone already in it gets to ride. A **handover** is what makes it decent: the guest goes to a person who already has the details, not to a dead end.

### 3.2 · Inspection {4 min}

```
python park.py rush
python park.py check 8
```

**You should see:** `5 of 5 passed. Sticker earned.`, and a table close to this one.

| | Before | After |
|---|---|---|
| Solved | 56 | 46 |
| Handed to a person | 0 | 14 |
| Typical time | 74.7 s | 5.6 s |
| Slow end (p95) | 225.1 s | 27.0 s |
| Model cost | 51.8 cents | 31.8 cents |

> [!PROVED]
> You solved ten fewer guests with Pip, and that made the night better. Ten of those fourteen used to wait minutes for an answer, and four never got one. Now all of them reach a person in under half a minute.

```quickcheck
Marisol asks why "solved" went down from 56 to 46. What do you tell her?
- "It is a small price for lower costs" :: The savings are 20 cents. That is not the reason.
- "The ride board was broken, so it doesn't count" :: It counts for the guests who asked.
+ "Those ten used to get an answer after minutes, while everyone behind them waited. Now a person takes them right away" :: Right. Say who gained, who lost, and by how much.
```

> [!ATWORK]
> Look up the default limits of the framework you use. LangGraph stops a run after a set number of steps, and since version 1.1.4 that default is **10,007**. It protects the framework from an endless loop. It doesn't protect your guests or your bill, because a run can cost a lot long before step 10,007. Set your own limit for steps, for time and for spend, and put all three in the first version. ([LangGraph docs](https://docs.langchain.com/oss/python/langgraph/graph-api))

## On your own

### Pick a challenge, then take the quiz {11 min}

### Challenge A · Think: how many workers are enough?

Sixty guests arrive in 10 minutes, one every 10 seconds. A normal conversation takes 5.6 seconds. How many workers are busy on average? Now suppose one guest in four gets stuck for 27 seconds. How many then? Is 3 enough?

<details><summary>Hint 1 · where to look</summary>

You need two numbers: how often a guest arrives and how long a worker stays busy with each.

</details>
<details><summary>Hint 2 · what to compare</summary>

If a guest arrives every 10 seconds and each takes 5 seconds, one worker is busy half of the time.

</details>
<details><summary>Hint 3 · the nudge</summary>

Busy workers = seconds per guest ÷ seconds between guests. For the second question, work out the average seconds per guest first.

</details>
<details><summary>Solution</summary>

- Normal night: 5.6 ÷ 10 = **0.56** workers busy.
- With stuck guests: (3 × 5.6 + 27) ÷ 4 = 10.95 seconds per guest. That gives **1.1** workers busy.

Three workers are plenty, once a conversation can't last longer than 27 seconds. Before the budget, a stuck guest held a worker for minutes, and no number of workers was safe. This little formula is called **Little's law**. Use it before you buy more capacity.

</details>

### Challenge B · Build: the same help for less

Keep the number of solved guests at 46. Find settings that bring the cost under **30 cents** and the slow end under **20 seconds**, with `check 8` still green.

<details><summary>Hint 1 · where to look</summary>

Look at `REQ-814` again. How many of its calls to the ride board were useful?

</details>
<details><summary>Hint 2 · what to compare</summary>

Compare the normal guest's 3 calls with your limit. How much room do you leave?

</details>
<details><summary>Hint 3 · the nudge</summary>

Change one limit by one or two steps, and stop as soon as "solved" drops.

</details>
<details><summary>Solution</summary>

`"max_tool_calls": 5` does it: 46 solved, slow end 18.0 seconds, 28.7 cents. A deadline of 15 seconds gives the same result by another road.

Going to 4 is one step too far: only 36 are solved. Guests with a ride question make four calls, so the budget cuts them off before the reply. Ten of them had already been paid. The best limit sits just above what a good conversation needs. You can only find it by measuring good conversations, so measure those first.

</details>

## Quiz

```quiz
1. An agent's average response time is 6 seconds, and users complain that it hangs. What do you look at next?
- The average of the last hour :: It is the average that hides the problem.
+ p95 and p99, then the trace of one slow request :: Right. Find the slow end, then find out what one of them was doing (Part 1).
- The number of workers :: You would be buying a cure before the diagnosis.
- The users' internet connections :: Possible, and unlikely to be your first finding.

2. A tool answers "still working, ask again later". How should the agent handle it?
- Ask again until it finishes :: That is what REQ-814 did.
- Never use slow tools :: Some work is slow. That is fine.
+ Ask a limited number of times, then hand over or finish later :: Right. The limit belongs in code, because the model will always find one more reason to ask (step 2.1).
- Tell the user it failed :: It did not fail. It is not finished.

3. Which set of limits protects you best?
- One very high limit on cost :: A cheap loop can run for hours below it.
- A line in the prompt: "don't use too many tools" :: Requests to the model are not limits.
+ A limit on steps, one on time and one on cost, checked in code :: Right. Each catches a kind of trouble that the others miss (step 2.1).
- A limit on the number of guests per day :: That stops good work along with the bad.

4. When is it right to turn a guest away at the door?
+ When they would wait longer for the agent than for a person :: Right. Early and with a handover (step 3.1).
- When their question looks difficult :: You can't tell before they start.
- Never, because every guest deserves an answer :: They get one, from a person, sooner.
- When the agent makes mistakes :: Then stop the agent, not the guest.
```

## Key takeaways

> [!TAKEAWAYS]
> - **An agent can always choose one more step.** Code has to hold the purse.
> - **Watch the slow end.** Averages hide the people who suffer.
> - **More workers don't fix a stuck one.** Decide when a conversation has to end.
> - **A tight limit does harm.** At 3 calls, 36 guests were paid and then handed to a person who might pay them again. Set it just above what a good conversation needs.
> - **Hand over early and with the details.** Giving up well is a feature.

**Next:** that is Day 2. Tomorrow starts with Lab 9 · Sandbags First, where a faster, happier Pip is about to go live.
