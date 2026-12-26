# Lab 9 · Sandbags First

> *Release 1.5 is faster, the smiles are up, and every test is green. Would you ship it?*

| | |
|---|---|
| **Time** | 70 min |
| **Level** | Basic Python |
| **You need** | Lab 8 finished, or your instructor's word: `python park.py catchup 9 WORD` |
| **You'll leave with** | A rule that decides who gets a new release, and when |

> [!STORY] Dex Okafor · platform lead
> "A new ride runs with sandbags in the seats before any guest sits down. Now I have release 1.5 of Pip on my desk. It answers in half the time and the smiles are up. Everyone wants it live before the fireworks. Run the sandbags first, please."

> [!OVERVIEW]
> You test a new release on fixed cases, let a few guests try it, and write the rule that decides whether it goes to everyone.
>
> New ideas: release, regression suite, canary, release gate, rollback

## Part 1 · Try the new Pip

> [!CONCEPT] Release
> A **release** of an agent is everything that shapes its answers: the model, the prompt, the policy it reads and the tools it has. Change one, and you have a new agent, even if no line of code changed. That's why each release here has a number that covers all four, like a recipe card that lists every ingredient.

### 1.1 · Run the suite {5 min}

```
python park.py release
python park.py suite 1.5
```

**You should see:** the live release is 1.4 on the model `pip-standard`. Then `Release 1.5: 18 of 18 green`.

**Why:** the suite is the cheapest test there is. It costs a few seconds, and no guest is involved.

> [!CONCEPT] Regression suite
> A **regression suite** is a fixed set of cases with known right answers. You run it before every release to find out whether something that used to work has stopped working. Think of a pilot's checklist: it's short, always the same, and nobody skips it because the last flight went well.

### 1.2 · Let a few guests try it {6 min}

```
python park.py canary 1.5 --percent 10
```

Read all five rows before you read the last line. Would you promote it?

**You should see:** two columns, and a verdict from the starter gate.

```
                1.4    1.5
  n             180    20
  smile_rate    0.922  0.95
  correct_rate  1.0    0.8
  wrong_money   0      4
  p95_s         5.6    2.8

  Your gate says: promote
```

**Why:** the gate looks at two numbers, smiles and speed. Both improved, so it says yes. It never looks at the two rows in the middle.

> [!CONCEPT] Canary
> A **canary** release goes to a small share of real guests while everyone else stays on the old one. Miners used to take a canary underground, because the bird noticed bad air before people did. Compare the two groups over the same minutes, so that weather, queues and moods are the same for both.

### 1.3 · Find out who was paid wrong {7 min}

If the Control Room is closed, run `python park.py start` in your first window. Search the page for `failed` (Ctrl+F, or Cmd+F on a Mac) and open one of those guests. Compare what they bought with what they got.

**You should see:** four guests, all on release 1.5: `REQ-9025`, `REQ-9137`, `REQ-9151` and `REQ-9200`. They bought the same kind of thing.

![The canary table in the Control Room with four wrong payments in the column for release 1.5](images/shots/lab09-canary.webp "Better on smiles, better on speed, wrong on money.")

**Why:** all four had a **half-used group pass**, and the policy says half the price. They got it all back. The new, smaller model misses that rule. The smile rate can't show it: on release 1.4 the same 20 guests also score 0.95. These four say thanks for half the money, too.

```quickcheck
The suite was 18 of 18 green. Why did it miss this?
- The suite is too small to be useful :: Eighteen good cases can be plenty. Size isn't the gap here.
- The suite ran on release 1.4 :: You ran it on 1.5 in step 1.1.
+ No case in it contained a half-used pass :: Right. A suite only guards the situations somebody thought of (step 1.3).
```

## Part 2 · Write the gate

![Three doors in a row: first harm, then enough evidence, then as good as before; speed and smiles stand outside as extras](images/diagrams/lab09-gate.svg "The order of the questions matters as much as the questions.")

### 2.1 · Decide: promote, hold or rollback {14 min}

Open `service/gate.py`. `decide(baseline, candidate)` gets the two columns as dictionaries and returns one word:

- `"promote"`: give it to everyone.
- `"hold"`: not enough evidence yet.
- `"rollback"`: send the guests back to the old release.

Here is what Dex and June agreed on. Turn it into code, and pay attention to the order.

- More wrong payments than the old release is never acceptable, however few guests took part.
- Fewer than `MIN_REQUESTS` guests is not enough to say yes.
- The correct rate may wobble by 0.02. More than that is a step back.
- Slightly slower is fine if the money is right.

Run `python park.py check 9` as you go.

**You should see:** the first five lines turn to `PASS`.

**Why:** you decide what "good" means before you see the numbers. Afterwards, everybody finds a reason to like the release they built.

> [!CONCEPT] Release gate
> A **release gate** is a rule, written down in advance, that turns measurements into a decision. It holds the line when people are tired, in a hurry, or in love with the new version. The height sign at a ride does the same job: nobody has to argue with a child's parents.

<details><summary>Hint 1 · where to look</summary>

Read the failing lines one by one. Each names a pair of releases and the answer it wanted.

</details>
<details><summary>Hint 2 · what to compare</summary>

One check has only 12 guests and a wrong payment. Two of your rules apply to it. Which one must win?

</details>
<details><summary>Hint 3 · the nudge</summary>

Harm can be proved by one guest. Safety can't. So ask about harm before you ask about the sample size.

</details>

### 2.2 · Run the canary again {3 min}

```
python park.py canary 1.5 --percent 10
```

**You should see:** the same table, and `Your gate says: rollback`.

> [!PROVED]
> The numbers did not change. The question did. A gate that asks about money first can't be charmed by speed.

```quickcheck
The smile rate is 0.95 for 20 guests on 1.5, and 0.922 for 180 guests on 1.4. What does that prove?
- Guests prefer 1.5 :: The gap is 0.028. For 20 guests, that is about half a person.
- 1.5 is safe to promote :: Four of those 20 were paid the wrong amount.
+ Almost nothing :: Right. With 20 guests, one smile moves the rate by 0.05. One wrong payment is different: it is harm you can point to (step 2.1).
```

Now turn it around. Say the canary had been clean. Guess first: after 20 guests without one wrong payment, how many in 100 could still go wrong? Then move the slider.

<div class="lab-toy" data-toy="clean"><noscript>After 20 clean guests, up to 14 in 100 could still go wrong. After 50, up to 6. After 300, up to 1.</noscript></div>

## Part 3 · Close the gap for good

### 3.1 · Teach the suite {8 min}

Open `suite/cases.json`. Add a case for a half-used group pass. `ORD-1351` is one: it cost $112.00. Copy the shape of the last line, and put a comma after the line before it. Then run the suite on both releases.

```
python park.py suite 1.4
python park.py suite 1.5
```

**You should see:** 1.4 is `19 of 19 green`. For 1.5, the last line says `wanted 5600, got 11200`.

**Why:** four guests were paid wrong to find this. From now on the suite finds it in seconds, and nobody has to be paid wrong again.

### 3.2 · Go live, and come back {5 min}

Practise the way back while nothing is on fire.

```
python park.py release 1.5
python park.py release 1.4
```

**You should see:** the live line changes to `model pip-flash`, then back to `model pip-standard`.

**Why:** a rollback must be one command that somebody has already tried. Notice what it does not do: the four wrong payments are still in the ledger.

> [!CONCEPT] Rollback
> A **rollback** puts the previous release back. It stops new damage. It doesn't undo old damage. Closing the tap doesn't dry the floor.

### 3.3 · See what a bigger canary costs {5 min}

```
python park.py canary 1.5 --percent 40
```

**You should see:** 84 guests on release 1.5, and 17 wrong payments in place of 4.

**Why:** a canary uses real people. Its size is the price you agree to pay for learning something. Start small, and go up in steps.

### 3.4 · Inspection {3 min}

```
python park.py check 9
```

**You should see:** `7 of 7 passed. Sticker earned.` If the last line is red, put release 1.4 back.

```quickcheck
You found a new kind of mistake in the canary. What comes first after the rollback?
+ Add a case to the suite that fails on the bad release :: Right. First make sure you can see the mistake at any time. Then fix it (step 3.1).
- Ask the model team for a better model :: You couldn't tell whether the new one is better.
- Run a larger canary to be sure :: You are sure. More guests would only mean more wrong payments.
```

> [!ATWORK]
> Anthropic's engineers suggest starting a suite with **20 to 50 cases taken from real failures**, and keeping regression suites near 100% green. They also warn about one-sided sets: if every case expects a refund, you train an agent that always refunds. Your suite has cases with $0.00 for that reason. One more habit: pin the exact version of the model you call. When the provider changes a model behind a name, you get a release that nobody tested. ([Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents))

## On your own

### Pick a challenge, then take the quiz {14 min}

### Challenge A · Think: right most of the time

A new Pip is right 75% of the time on a hard case. You run the case three times and all three are green.

1. How likely is that, by luck?
2. A guest writes three times about three hard cases. How likely is it that Pip gets at least one wrong?
3. What would you change in the suite?

<details><summary>Hint 1 · where to look</summary>

One try is right with 0.75. Two tries in a row are right with 0.75 × 0.75.

</details>
<details><summary>Hint 2 · what to compare</summary>

"At least one wrong" and "all three right" together make 100%.

</details>
<details><summary>Hint 3 · the nudge</summary>

One green run tells you that it can work. What tells you that it always works?

</details>
<details><summary>Solution</summary>

1. 0.75 × 0.75 × 0.75 = **42%**. Three greens in a row are quite likely for an agent that is wrong every fourth time.
2. 100% − 42% = **58%**.
3. Run each case several times, and count a case as green only if **every** run is right. Testers call this *pass^k*: right k times in a row. Do it for cases where money moves, because there "usually" isn't good enough.

Our Pip is scripted, so it gives the same answer every time. Your agents won't.

</details>

### Challenge B · Build: the smallest canary that sees it

June wants as few guests as possible in the experiment. Find the smallest `--percent` at which your gate still says `rollback`. How many guests were on 1.5, and how many were paid wrong?

<details><summary>Hint 1 · where to look</summary>

Your gate needs one wrong payment. Try small numbers.

</details>
<details><summary>Hint 2 · what to compare</summary>

Compare the row `n` with the row `wrong_money` as you go down.

</details>
<details><summary>Hint 3 · the nudge</summary>

Go below 5.

</details>
<details><summary>Solution</summary>

| Percent | Guests on 1.5 | Wrong payments | Gate |
|---|---|---|---|
| 1 | 1 | 0 | hold |
| 2 | 4 | 0 | hold |
| **3** | **7** | **1** | **rollback** |
| 5 | 12 | 2 | rollback |

Three percent was enough tonight, with some luck. If one guest in twelve triggers a mistake, seven guests will often miss it. That is why a small canary must say **hold** and not **promote** when it sees nothing. Watch longer, or go up a step.

</details>

## Quiz

```quiz
1. Your team changes one sentence in the agent's prompt. What does that call for?
- Nothing, no code was changed :: The agent doesn't care where the change was made.
+ The same suite and canary as any release :: Right. The prompt is one of the ingredients (Part 1).
- A quick look at one reply :: One reply is one case, picked by you.
- A new model :: One change at a time, or you won't know which one did it.

2. Which number should a release gate check first for an agent that books travel?
- Average reply length :: Easy to measure, and it tells you nothing about trips.
- Customer smiles :: The four guests with too much money were smiling.
+ Wrong or double bookings compared with the old release :: Right. Look for harm first (step 2.1).
- Cost per conversation :: It matters once the bookings are right.

3. A colleague compares this week's canary with last month's numbers. What is the risk?
+ Something else changed between the two, such as the season or the queue :: Right. Compare both groups in the same minutes (step 1.2).
- Last month's numbers are always better :: Not always. That's the point: you can't tell.
- The canary has too many guests :: The size isn't the trouble here.
- None, more history is better :: Not if the conditions differ.

4. A bad release was live for an hour and has been rolled back. Are you done?
- Yes, the old release is known to be good :: For new guests, yes.
- Yes, if the suite is green :: The suite says nothing about the last hour.
+ No, the damage of that hour is still there and someone has to find it :: Right. A rollback closes the tap (step 3.2).
- No, first delete the bad release :: Keep it. You need it to test your new case.
```

## Key takeaways

> [!TAKEAWAYS]
> - **Model, prompt, policy and tools are one release.** Change one, test all.
> - **Ask about harm first.** One bad payment proves harm. Twenty good ones don't prove safety.
> - **Write the gate before you see the numbers.** Later, everyone has a favourite.
> - **Every miss becomes a test case.** Pay for a lesson once.
> - **Rollback stops the leak.** It doesn't dry the floor.

**Next:** Lab 10 · Count the Till. The bad release is gone. The money it gave away is still gone too.
