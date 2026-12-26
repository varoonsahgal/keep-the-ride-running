# Cheat sheet

> *Fold it twice and keep it with your radio.*

<div class="hand-title"><h1>The operator's card</h1><p>Keep the Ride Running · AI agents in production</p></div>

<div class="printbar"><span>Three days on one page</span><button type="button" onclick="print()">Print this page</button></div>

## Twelve rules

1. **A reply is a claim. The ledger is the fact.** Measure outcomes.
2. **Find the first wrong step**, not the last error.
3. **One decision, one key.** Repeat the call, not the payment.
4. **"I don't know" is a valid state.** Look it up. Don't guess.
5. **Write the intention before you act.** Ask the model once.
6. **A yes covers what the person saw**, for a limited time.
7. **Text is data. Code decides.** Check the action, not the words.
8. **An agent can always take one more step.** Limit steps, time and money.
9. **Ask about harm first.** Speed never buys back a wrong payment.
10. **Rollback is not repair.** Count the till, in both directions.
11. **Alert on harm, after a streak, with a first action.**
12. **Stop, keep, find, fix and prove, repair and report.**

## When something is wrong

| Move | Do | Don't |
|---|---|---|
| **1 · Stop** | Switch off the one ability that does harm | Look for the cause first |
| **2 · Keep** | Copy data, logs and the live version | Restart and hope |
| **3 · Find** | Trace one guest per kind of problem | Stop at the first cause |
| **4 · Fix and prove** | Send new guests through, count again | Trust "it should work now" |
| **5 · Repair and report** | Put each guest right. How many, since when, what next | Name a person as the cause |

## Which failure is it?

| What happened | Try again? | How |
|---|---|---|
| Too many calls (429) | Yes | Wait as long as it says |
| Server busy (503) | Yes | Wait longer each time, add a random bit |
| No answer (timeout) | Yes, **with the same key** | Then look it up. If still unknown, say so |
| Bad password or key (401) | No | Fix the key |
| Wrong request (400) | No | Fix the request |
| The last few calls all failed | No, open the breaker | One test call after a rest |

Retry in **one** layer. Three layers with three tries each make 27 calls.

## States of an operation

`proposed` → `awaiting_approval` → `executing` → `settled` · `uncertain` · `failed`

- Write the state **before** the risky step.
- `executing` after a crash means: money may have moved. Same key, ask again.
- `settled` and not told: send the message.

## A guard in five questions

1. Is this tool on the list for this role?
2. Does the thing belong to the person who is **logged in**?
3. Is the amount within a limit that code knows?
4. Is the switch on?
5. Does it need a person's yes, and is that yes for **this** exact thing?

**Rule of Two:** reads strangers' text · reaches private data · changes the world. Have at most two, or put a person in between.

## A release gate in order

1. More harm than the old one → **rollback**
2. Too few guests → **hold**
3. Less often right → **rollback**
4. Otherwise → **promote**

Right 75% of the time means three in a row only 42% of the time. Run each case several times.

## Looks true, isn't

| Looks true | What we saw |
|---|---|
| "Pip said it's done, so it's done." | Nine guests got good news. Five got the right money (Lab 1) |
| "A timeout means it failed." | The money had moved. Only the answer was lost (Lab 3) |
| "More retries make it more reliable." | 145 calls to a system that was down, in place of 16 (Lab 4) |
| "The key stops every double payment." | The model was asked again and chose another amount (Lab 5) |
| "It was approved." | $180 was. $240 went out (Lab 6) |
| "We told it not to follow notes." | The kind note worked as well as the bossy one (Lab 7) |
| "Add more workers." | 40 workers, and the slow end still took 212 seconds (Lab 8) |
| "All tests are green." | 18 of 18, and four guests paid wrong (Lab 9) |
| "We rolled back, so we're done." | The wrong payments were still there at dawn (Lab 10) |
| "The replies look fine." | Unconfirmed refunds piled up behind them (Lab 11) |

## Your Monday list

Ask these about one real agent. Circle the first "no". Start there.

- [ ] Do we count **outcomes** from the system of record, not from the replies?
- [ ] Can I see **every step** of one request within two minutes?
- [ ] Can each risky action run **twice** without harm?
- [ ] Do we know which failures we **retry**, and in which layer?
- [ ] Can I **kill** the process at any moment?
- [ ] Does an approval cover the **exact** action, and does it expire?
- [ ] Would a **hostile sentence** in our data change what the agent may do?
- [ ] Is there a hard limit on **steps, time and money** per run?
- [ ] Can a **bad release** be stopped by a rule, and reversed by one command?
- [ ] Does somebody **compare** the agent's records with the real ones, on a schedule?
- [ ] Does every alert have a **first action**?
- [ ] Have we **practised** an incident this quarter?

## Commands

| Command | What it does |
|---|---|
| `run` *scene* · `work` | play a scene · finish what waits |
| `score` · `ledger` · `ops` | the numbers · the money · our records |
| `chat` *REQ* · `trace` *REQ* | the conversation · every step |
| `switch issue_refund off` | the red button |
| `release` *N* · `policy` *VERSION* · `rotate-key` | put a setting back |
| `replay short` · `books --repair` | ask Pip again · fix or hand over |
| `check` *N* · `catchup` *N WORD* | inspect · install a finished file |
| `reset` · `help` | empty the park · list everything |
