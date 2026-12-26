# Writing rules for Keep the Ride Running

Who reads this: a developer or operations engineer in a live class, on a second monitor, typing in a terminal and an editor while reading. They skim. Every sentence earns its place. Components and syntax: `COMPONENTS.md`.

## Voice
- Plain, direct, specific. Sentences under about 22 words. One idea per paragraph. Active voice.
- Theme voice (Gravity Grove, the park) only in titles, story beats and takeaways. Instructions stay plain.
- No filler, no hype adjectives, no rhetorical questions in body text. Put a thing where it is used, never "see above".
- One everyday analogy per hard idea (a coat-check ticket for an idempotency key, a fuse for a circuit breaker).

## Steps
- Each step reads on its own: which file or command, then one bold **You should see:**, then one **Why:** of two sentences at most.
- Explain every term where it first appears (`[!CONCEPT]`), with an example from this lab.
- The main code fix is never on the page. The page says what the code must do and which traps to avoid. The hint ladder and the check do the rest. A catch-up word rescues anyone who is stuck.

## Exercises
- Guided, then challenge, then break-fix where it fits. Never copy-paste only.
- Never show the cause of a planted fault before the attempt.
- Solo only. The kit supplies everything.
- No text references a future lab, except the `Next:` line.

## Facts and honesty
- Every number and every output comes from a real run of the kit. Transcripts are in `brief/runs/`. Re-run `tools/verify_kit.py` and `tools/verify_gameday.py` (kept out of the public repo, because they contain pieces of the solutions) after any change to the kit, then rebuild the zip with `tools/build_kit.py`.
- Outside facts carry a source link. If a source can't be opened, the claim goes.
- No client names. Gravity Grove, TokenBooth and the cast only.

## Quick checks, quizzes, challenges
- One quick check per Part, right after its key action. Three options, asks *why*. Vary the position of the right one.
- Quiz: four questions, four options, decisions at work. Feedback names the step.
- Two challenges per lab: **A · Think** and **B · Build**. Three hints, no answer in hint 3, then a collapsed solution.

## Don't break
- The header table shape, the `{N min}` chips (they sum to the lab's Time), file names in `docs/downloads/`.
