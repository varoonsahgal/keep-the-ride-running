# Lab 4 · When the Ride Stops

> *TokenBooth is down. Pip has called it 140 times. Pip is not helping.*

| | |
|---|---|
| **Time** | 65 min |
| **Level** | Basic Python, classes |
| **You need** | Lab 3 finished, or your instructor's word: `python park.py catchup 4 WORD` |
| **You'll leave with** | An outage night that spares the payment company, and the price of doing so |

> [!STORY] Dex Okafor · platform lead
> "TokenBooth had a bad five minutes last night. Their engineer rang me and asked, very politely, if we could stop hammering them while they restart. Forty guests, a hundred and forty calls to a system that was already on the floor. Every one of those was us."

> [!OVERVIEW]
> You write one function that decides for every tool: try again, wait, or don't even call.
>
> New ideas: retry storm, backoff, jitter, deadline, circuit breaker

## Part 1 · Count the calls

### 1.1 · Play the outage {3 min}

```
python park.py run outage
```

**You should see:** 40 guests, 5 completed, and `Calls to TokenBooth    145`.

**Why:** the guests who arrived during the outage could not be paid by anyone. The calls did nothing except keep TokenBooth busy.

### 1.2 · See one guest's share {4 min}

```
python park.py trace REQ-407
```

**You should see:** several red `payments.refund` spans marked `unavailable`, one straight after the other, with no pause between them.

**Why:** your code from Lab 3 is safe: nobody was paid twice. It is also rude. Being safe for the guest and being kind to the provider are two different jobs.

> [!CONCEPT] Retry storm
> A **retry storm** is what happens when everyone tries again at once. A lift gets stuck, so forty people press the button, again and again. Each person's retry is reasonable. Together they keep the system from getting up. Retries also multiply: if each of five layers tries three times, one click becomes 243 calls at the bottom.

```quickcheck
Five guests were completed before anything changed. After you fix the retries, how many will be?
- All 40, because retries will work properly :: TokenBooth is down for five minutes. No retry code can bring it back.
+ Still 5, with far fewer calls :: Right. You can't fix their outage. You can stop making it longer, and keep the 35 refunds safe for later.
- Fewer than 5 :: The five happen outside the outage. Nothing you do here touches them.
```

## Part 2 · Try again, politely

Open `service/resilience.py`. Every tool already goes through `call(ctx, system, fn)`. It calls `fn()` once and hopes.

### 2.1 · Choose what is worth another try {4 min}

`RETRY` is an empty set. Fill it with the error kinds where a moment later could change the answer. Pick from this list, which is every kind a tool can raise:

`timeout` · `rate_limited` · `unavailable` · `bad_credential` · `invalid_request` · `circuit_open` · `denied`

Set `MAX_ATTEMPTS` to a small number, 3 or more.

**You should see:** nothing changes yet, because `call` does not use the set until step 2.3.

**Why:** you made this decision once in Lab 3, inside the payment code. Here you make it once for every tool.

### 2.2 · Decide how long to wait {7 min}

`wait_before(attempt, error)` returns the seconds to wait. `attempt` is 1 after the first failure. Make it do three things:

1. If the error is `rate_limited`, wait exactly what you were told: `error.info["retry_after"]`.
2. Otherwise double the wait each time: 1, 2, 4 seconds.
3. Add a little randomness with `random.random()`, which returns a number from 0 to 1.

**You should see:** two checks turn to `PASS` in `python park.py check 4`: `Waits grow between tries` and `Waits are not all the same`.

**Why:** the growing wait gives the system room. The randomness keeps forty callers from coming back in the same second.

> [!CONCEPT] Backoff and jitter
> **Backoff** means waiting longer after each failure. **Jitter** is a small random extra. Without jitter, forty callers who failed together wait the same four seconds and return together, like a crowd let through one gate. With jitter they arrive spread out.

### 2.3 · Write the loop, with a deadline {14 min}

Now make `call` use both. In words:

1. Try `fn()`. If it works, return the result.
2. If it fails with a kind that is not in `RETRY`, raise the error at once.
3. If it was the last attempt, raise.
4. Work out the wait. If waiting would take the whole call past `DEADLINE_S`, raise now.
5. Otherwise wait with `ctx.clock.sleep(...)` and go round again.

Use `ctx.clock.now()` for time. Don't use Python's `time.sleep`: the park has its own clock, so five minutes of outage take a second to play.

**You should see:** three more checks pass: `A short outage is ridden out`, `429 waits as long as it was told` and `The whole call stays inside its deadline`.

**Why:** a guest will not wait for ever, so neither should the code. Check the deadline before you wait, not after.

> [!CONCEPT] Deadline
> A **timeout** limits one try. A **deadline** limits all tries together, waits included. Three tries of five seconds plus waits of one and two seconds is 18 seconds. If the guest gives up after ten, you did most of that work for nobody.

<details><summary>Hint 1 · where to look</summary>

You need three things before the loop starts: the time now, a count of attempts, and the loop itself.

</details>
<details><summary>Hint 2 · what to compare</summary>

Compare two times: now plus the wait, and the start plus `DEADLINE_S`.

</details>
<details><summary>Hint 3 · the nudge</summary>

`while True`, one `try`, one `except ToolError as e`. Inside the `except`, every reason to stop is an `if` that raises. What is left at the bottom is the sleep.

</details>

```quickcheck
TokenBooth answers "429, come back in 9 seconds". Your backoff says 2 seconds. What do you wait?
- 2 seconds, to keep the guest happy :: You will be refused again, and you spent an attempt on it.
+ 9 seconds, if that still fits inside the deadline :: Right. They told you when it will work. If 9 doesn't fit, stop and say so (steps 2.2 and 2.3).
- 11 seconds, to be safe :: They gave you a number. Use it.
```

## Part 3 · Stop calling a dead system

![Three states: closed, open and one test call, with arrows for five failures, thirty seconds and success](images/diagrams/lab04-breaker.svg "Closed means calls flow, like electricity. Open means nobody calls. After a rest, one call tests the water.")

> [!CONCEPT] Circuit breaker
> A **circuit breaker** remembers failures across all guests. After several in a row it **opens**: for a while nobody calls, and everyone gets an instant "not now". After a rest it lets a call through. If that works, it **closes** and life goes on. The fuse box at home does the same job: it cuts the power before the wiring burns.

### 3.1 · Build the breaker {10 min}

Fill in two methods of `Breaker`. It already has `failures` and `opened_at`.

- `record(ok, now)`: after a success, reset both fields. After a failure, count it. When the count is `TRIP_AFTER` **or more**, set `opened_at` to `now`. That way a failed test call after the rest starts a new rest.
- `allow(now)`: return `True` when the breaker is closed, or when `COOL_OFF_S` seconds have passed since it opened.

Then use it in `call`. Before each try, get the breaker with `breaker_for(ctx, system)`. If `allow` says no, raise `CircuitOpen(...)` from `grove.errors`. After each try, `record` what happened. Count only the kinds in `RETRY`: a wrong request is our fault, not a sign that they are down.

**You should see:** `The breaker opens, then lets one through after a rest` turns to `PASS`.

**Why:** retries protect one guest from a hiccup. The breaker protects the other system from all your guests.

### 3.2 · Send payments through it {11 min}

`payments.refund` still has its own loop from Lab 3. Two retry loops, one inside the other, multiply. Open `service/payments.py` and hand the retrying over:

1. Move the code that makes one attempt into a small inner function.
2. Call it with `resilience.call(ctx, "payments", attempt)`.
3. Keep what is special about payments: the key, the two errors that mean `failed`, and the look-up at the end.
4. Skip the look-up while the breaker is open: `resilience.breaker_for(ctx, "payments").allow(ctx.clock.now())`.

**You should see:** `Outage night: fewer than 60 calls to a dead system` turns to `PASS`.

**Why:** retry in one layer only. The layer that owns it can also count, wait and stop.

<details><summary>Hint 1 · where to look</summary>

The `for` loop goes away. So do the `except` branches for timeouts and rate limits, because `call` handles those now.

</details>
<details><summary>Hint 2 · what to compare</summary>

`call` can now raise `CircuitOpen`. Compare what that means for the guest with what a timeout means. Both end in the same word.

</details>
<details><summary>Hint 3 · the nudge</summary>

`refund` becomes short: one `try` around `resilience.call`, one `except` for hopeless errors, one for everything else, then the look-up.

</details>

### 3.3 · Play the outage again {4 min}

> [!PREDICT]
> The breaker cuts the calls. Does it also change how many guests get paid tonight? Decide before you run it.

```
python park.py run outage
python park.py trace REQ-410
python park.py check 4
python park.py check 3
```

**You should see:** `Calls to TokenBooth    16`, or 15 if you allow more attempts. The trace of `REQ-410` has no payment span at all: the breaker was open, so nobody called. Both checks are green.

![The Control Room after the fix, with 16 calls to TokenBooth, 5 texts sent and 35 tickets waiting](images/shots/lab04-after.webp "Same 5 guests completed, 16 calls. The other 35 are marked failed, because the ledger has no payment for them. Pip told them so honestly, and each has a ticket on the right.")

> [!PROVED]
> The same 5 guests are paid, with 16 calls in place of 145. It isn't free. With `TRIP_AFTER = 1000` the same night pays 20 guests and makes about 123 calls. The breaker put off 15 refunds to spare TokenBooth, and they wait in tickets. How much sparing is right is a business decision.

```quickcheck
The breaker is open and a new guest asks for a refund. Why is an instant "not now" better than trying?
- It makes the success rate go up :: It changes nothing in the score. Nobody can be paid right now.
- The guest is less likely to complain :: Perhaps, but that is luck.
+ Trying costs the guest up to 20 seconds and the provider another call, for the same answer :: Right. You already know how it ends (step 3.3).
```

> [!ATWORK]
> Amazon's engineers call retries "selfish": your retry improves your own odds and takes capacity from everyone else. They retry in **one layer** and always add jitter. They are also careful with breakers, because a system that behaves differently during an outage is hard to test. Their alternative is a retry budget: retries spend tokens, and when the tokens run out, retries stop. ([AWS Builders' Library](https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter))

## On your own

### Pick a challenge, then take the quiz {8 min}

### Challenge A · Think: do the multiplication

At your company the model calls a tool at most 3 times in total. Your `call` makes at most 4 tries. The HTTP library underneath makes at most 3. One guest asks one question while the payment system is down, and there is no breaker. How many calls arrive? Which layer should keep its retries?

<details><summary>Hint 1 · where to look</summary>

Each layer repeats everything below it.

</details>
<details><summary>Hint 2 · what to compare</summary>

Which layer knows the idempotency key, the deadline and the `retry_after` value?

</details>
<details><summary>Hint 3 · the nudge</summary>

Multiply, don't add.

</details>
<details><summary>Solution</summary>

3 × 4 × 3 = **36 calls** for one guest.

Keep the middle layer. It knows the key, the deadline and what the error means. Set the HTTP library to one try. Give the model a clear result, such as `uncertain`, so it has no reason to call again. Many client libraries retry by default, so look up the setting before you count on it.

</details>

### Challenge B · Build: tune the breaker

Find values for `TRIP_AFTER` and `COOL_OFF_S` that bring the outage to **10 calls or fewer**, with `check 4` still fully green. Then find a value that makes one check go red, and explain why.

<details><summary>Hint 1 · where to look</summary>

The outage lasts 300 seconds. Work out how often the breaker lets a test call through.

</details>
<details><summary>Hint 2 · what to compare</summary>

Compare `TRIP_AFTER` with the number of failures in the check `A short outage is ridden out`.

</details>
<details><summary>Hint 3 · the nudge</summary>

Change one number at a time. A longer rest saves test calls. A lower trip point saves calls at the start, until it goes too far.

</details>
<details><summary>Solution</summary>

| TRIP_AFTER | COOL_OFF_S | Calls | check 4 |
|---|---|---|---|
| 5 | 30 | 16 | green |
| 3 | 30 | 13 | green |
| 3 | 60 | **10** | green |
| 2 | 60 | 9 | red |

With `TRIP_AFTER = 2`, a short hiccup of two failures opens the breaker, and a refund that would have worked on the third try is turned away. A nervous breaker turns small problems into big ones. A longer rest has a price too: after TokenBooth recovers, guests wait up to `COOL_OFF_S` before anyone notices.

</details>

## Quiz

```quiz
1. Your agent's search tool fails for two seconds, twice a day. What fits best?
+ A few retries with backoff and jitter :: Right. The next try will very likely work, and few callers are involved (step 2.2).
- A circuit breaker that opens after one failure :: It would turn a two-second hiccup into a long outage (Challenge B).
- No retries, and an error for the user :: The user would do the retry for you, by hand.
- A ten-minute timeout :: One slow try is worse than two quick ones.

2. Two hundred agents fail at the same moment and all wait exactly four seconds. What happens next?
- The system recovers, because everyone waited :: They come back together and knock it over again.
+ Two hundred calls arrive in the same second :: Right. That is what jitter is for (step 2.2).
- The breaker closes :: Waiting does not close a breaker. A success does.
- Nothing, because four seconds is long enough :: It might be, for one caller.

3. Which error should a breaker NOT count?
- 503, service unavailable :: This is the sign that they are down.
- A timeout :: Slow and silent is also a sign of trouble.
+ 422, our request had a negative amount :: Right. They answered quickly and correctly. The problem is on our side (step 3.1).
- 429, too many requests :: They are asking you to slow down. That counts.

4. Your agent runs as 20 separate processes. Each keeps its own breaker in memory and trips after 5 failures. The provider goes down. How many failed calls arrive before every breaker is open?
- 5, because the breaker trips after five :: Each process counts only its own failures.
- 20, one for each process :: One failure opens nothing. Each needs five.
+ 100, because no process sees the others' failures :: Right. Your breaker lives in the memory of one process (step 3.1). Share its state, or choose the number with all 20 in mind.
- None, the breakers are already closed :: Closed means that calls go through.
```

## Key takeaways

> [!TAKEAWAYS]
> - **Retries are for hiccups. Breakers are for outages.** You need both.
> - **Wait longer each time, and never all together.** Backoff plus jitter.
> - **Retry in one layer.** Three polite layers make one rude crowd.
> - **A deadline covers everything,** waits included. Check it before you wait.
> - **You can't fix their outage.** You can keep your guests' refunds safe until it ends.

**Next:** that is Day 1. Tomorrow starts with Lab 5 · Power Cut, where the thing that fails is Pip itself.
