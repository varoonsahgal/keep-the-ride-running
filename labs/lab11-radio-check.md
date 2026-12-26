# Lab 11 · Radio Check

> *The radio crackles all night. So when it matters, nobody listens.*

| | |
|---|---|
| **Time** | 45 min |
| **Level** | Basic Python |
| **You need** | Lab 10 finished, or your instructor's word: `python park.py catchup 11 WORD` |
| **You'll leave with** | Two alerts that catch real trouble and sleep through a busy night |

> [!STORY] Dex Okafor · platform lead
> "Last night my radio said BUSY PARK. I know the park is busy. I am standing in it. So I turned the radio off. Forty minutes later the refunds stopped working, and I heard about it from a man in a flamingo hat."

> [!OVERVIEW]
> You read four recorded nights, decide what deserves to wake somebody, and write two alert rules that get all four right.
>
> New ideas: alert or dashboard, signal, streak, first action

## Part 1 · Listen to the noise

### 1.1 · Play the alerts {3 min}

```
python park.py alerts
```

**You should see:** the only rule, **Busy park**, pages on the busy night at minute 31. It stays silent on the outage night and on the leak night.

**Why:** the rule watches how many guests there are. A busy night is a good night. The rule wakes people for success and sleeps through failure.

> [!CONCEPT] Alert or dashboard
> An **alert** interrupts a person now. A **dashboard** waits until someone looks. Two questions sort them: does somebody have to act within minutes, and do they know what to do? Two times yes makes an alert. Everything else is a dashboard. A smoke alarm wakes you. The electricity meter doesn't.

### 1.2 · Read the nights {8 min}

```
python park.py nightlog quiet --start 98
python park.py nightlog outage --start 46 --count 10
python park.py nightlog leak --start 36 --count 24
```

For each night, write down one column and the minute in which it starts to look bad. One of the three only looks like trouble.

**You should see:** three tables. Decide first, then compare.

<details><summary>Compare with ours</summary>

- **quiet:** from minute 100 the completion rate is 0.5, with 2 guests a minute.
- **outage:** at minute 50 the completion rate falls from 0.98 to 0.33.
- **leak:** the completion rate looks healthy all night. One other column climbs, a step at a time.

![Four small charts of the completion rate over two hours with the unconfirmed refunds below; only the outage and the leak night show real trouble](images/diagrams/lab11-four-nights.svg "The same four nights as lines. The dip at the end of the quiet night is one guest out of two.")

</details>

**Why:** one guest out of two is 50%. So is fifty out of a hundred. A rate without a count can't tell you which.

```quickcheck
Why does the leak night look healthy if you watch the completion rate?
- The leak is too small to matter :: By minute 57 there are six guests whose money nobody can confirm.
+ Pip answers those guests politely, and the refunds pile up as unconfirmed behind it :: Right. Every single reply is fine. The pile is the signal (step 1.2).
- The log is missing some minutes :: All minutes are there.
```

## Part 2 · Teach the rules patience

### 2.1 · Wait for a streak {10 min}

Open `service/alerts.py`. A rule already has the fields `for_minutes` and `min_requests`, and `first_fire` ignores both. Change it:

- Page only when the rule has been broken for `for_minutes` minutes **in a row**.
- Skip a minute with fewer than `min_requests` guests. It proves nothing, good or bad.

Return the minute in which the streak becomes long enough.

**You should see:** `python park.py alerts` prints the same table as before, because the only rule asks for a streak of 1.

**Why:** patience costs a few minutes and buys trust. On the quiet night there's a dip at minutes 44 and 45 that heals before anyone could reach a laptop.

> [!CONCEPT] Signal and streak
> A **signal** is the number a rule watches. Choose one that a guest would feel. A **streak** is how long it must stay bad. A shorter streak means faster news and more false alarms. Every alert is a trade between those two, and you choose where to stand.

<details><summary>Hint 1 · where to look</summary>

`broken(rule, minute)` already answers the question for one minute. You need something that remembers the minutes before.

</details>
<details><summary>Hint 2 · what to compare</summary>

There are three kinds of minute: broken, fine, and too quiet to judge. What does each one do to your counter?

</details>
<details><summary>Hint 3 · the nudge</summary>

A fine minute sets the counter back to zero. A minute without evidence leaves it alone.

</details>

### 2.2 · Write two rules {10 min}

Replace **Busy park** with two rules of your own:

- one that catches the outage within 10 minutes and ignores the end of the quiet night
- one that catches the leak within 20 minutes

Each rule needs a `first_action`: a command that exists, such as `python park.py switch issue_refund off`. Ask what you would want to read at three in the morning.

**You should see:** numbers in two columns only, `outage` and `leak`. The columns `quiet` and `busy` show a dash for both rules.

**Why:** two rules, each about harm to a guest. Together they cover the night that is loud and the night that is silent.

> [!CONCEPT] First action
> A **first action** is the one thing to do when the alert rings, written into the alert itself. "Error rate high" gives you a puzzle. "Refunds are failing. Switch them off with this command" gives you a start. If you can't write a first action, you probably have a dashboard and not an alert.

### 2.3 · Inspection {3 min}

```
python park.py check 11
```

**You should see:** `5 of 5 passed. Sticker earned.`

> [!PROVED]
> Four nights, two pages, both real. The radio is worth listening to again.

```quickcheck
Your outage rule pages at minute 54. The trouble began at minute 50. Is that too slow?
- Yes, it should page in the first bad minute :: Then it would also page for the two-minute dip on the quiet night.
+ It depends on what four minutes cost, and here they buy a page you can trust :: Right. Speed and trust are a trade. Choose it on purpose (step 2.1).
- No, slower is always better :: On the leak night, slower means more guests without an answer.
```

> [!ATWORK]
> A 2026 paper followed one team's agent for eight weeks and counted **22 silent failures**. People looking at what the user saw caught about **70%** of them, and some lived for weeks before anyone noticed. The author calls the typical case *fail-plausible*: the output looks fine and is wrong. So keep your two alerts, and also have a person read a few real conversations every day. ([Paper](https://arxiv.org/abs/2606.14589))

## On your own

### Pick a challenge, then take the quiz {11 min}

### Challenge A · Think: three alerts for an interview

Last month, three teams each had 5 real incidents.

- Team Red got 50 pages. All 5 incidents were among them.
- Team Blue got 4 pages, all real. One incident was found by a guest.
- Team Green got 5 pages, all real, each about two hours after the start.

Which team would you like to join, and what would you fix first in each?

<details><summary>Hint 1 · where to look</summary>

Ask three questions of each team. How many pages were real? How many incidents were caught? How fast?

</details>
<details><summary>Hint 2 · what to compare</summary>

Red catches everything, and so does Green. What does each of them pay for it?

</details>
<details><summary>Hint 3 · the nudge</summary>

Think about the 46th page of the month, at four in the morning.

</details>
<details><summary>Solution</summary>

| Team | Pages that were real | Incidents caught | Speed | Fix first |
|---|---|---|---|---|
| Red | 5 of 50 = 10% | 5 of 5 | fast? | Delete or merge rules. People have stopped listening. |
| Blue | 4 of 4 = 100% | 4 of 5 | fast? | Add one rule for the kind they missed. |
| Green | 5 of 5 = 100% | 5 of 5 | 2 hours | Shorten the streak. They have room for a false alarm. |

Blue is in the best shape: one rule away from good. The first two columns are called **precision** and **recall**, and the third is **detection time**. Judge an alert by all three. Anyone can win one of them by giving up the others.

</details>

### Challenge B · Build: catch the leak sooner

The solution that most people find pages for the leak at about minute 53. Catch it **before minute 50** and keep `check 11` at 5 of 5.

<details><summary>Hint 1 · where to look</summary>

Read the leak night again from minute 42, and look at what `uncertain_open` does on the quiet night.

</details>
<details><summary>Hint 2 · what to compare</summary>

You have two knobs: `value` and `for_minutes`. What is the highest number on a healthy night?

</details>
<details><summary>Hint 3 · the nudge</summary>

A healthy night never goes above 1.

</details>
<details><summary>Solution</summary>

| Rule for `uncertain_open` | Leak found at | Healthy nights |
|---|---|---|
| more than 3 for 3 minutes | 53 | silent |
| more than 2 for 2 minutes | 49 | silent |
| more than 1 for 3 minutes | 47 | silent |
| more than 1 for 1 minute | 45 | silent |
| more than 0 for 1 minute | too early | **pages on both** |

More than 1 for 3 minutes is a good place to stop. The last rule that works, 1 minute, sits right at the edge of what a healthy night does. Four recorded nights are not a year of nights. Leave some room.

</details>

## Quiz

```quiz
1. Which of these deserves to wake someone at night?
- CPU of the server is at 85% :: Guests don't feel CPU. Put it on a dashboard.
- 2,000 conversations today, a new record :: Good news can wait until breakfast.
+ Less than half of the bookings of the last ten minutes were confirmed :: Right. Guests are hurt now, and someone can act (Part 1).
- The model provider announced a new version :: Read it with your coffee.

2. An alert fires every night and nobody acts on it. What do you do?
- Send it to more people :: More people will ignore it together.
- Leave it, one day it may be real :: On that day nobody will look.
+ Change it or delete it :: Right. Each false alarm teaches people not to listen.
- Make it louder :: Loud and useless is still useless.

3. Between 3 and 4 in the morning you have two users. One conversation fails. Should you page?
+ No, one out of two is not evidence. Skip quiet minutes, or judge over a longer time :: Right. Look at the count next to the rate (step 2.1).
- Yes, 50% is a disaster :: It is one person.
- Yes, but only on weekdays :: The day doesn't change the arithmetic.
- No, never alert at night :: A real outage at night is still an outage.

4. What must every alert contain?
- A graph :: Nice to have.
- The name of the person who wrote it :: They may be on holiday.
- The word CRITICAL :: Then everything is critical.
+ What is wrong for the user, and the first thing to do :: Right. A page should start an action, not a search (step 2.2).
```

## Key takeaways

> [!TAKEAWAYS]
> - **Alert on harm, not on activity.** Busy is good news.
> - **A rate needs a count.** One out of two is not an outage.
> - **Patience buys trust.** Wait for a streak, and people keep listening.
> - **Watch what piles up.** Quiet failures show in the pile, not in the replies.
> - **Silence is not health.** If guests drop to zero, both of your rules stay quiet. That is the price of skipping quiet minutes, so watch for no traffic as well.

**Next:** Lab 12 · Fireworks Night. The park is full, the sky is dark, and your radio just crackled.
