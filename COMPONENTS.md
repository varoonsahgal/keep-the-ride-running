# Authoring components (Markdown → HTML)

Labs are Markdown files in `labs/`, built into `docs/labNN.html` by `tools/build.mjs` (`cd tools && npm run build`). Pages in `pages/*.md` use the same components. Raw HTML is allowed but rarely needed. After building, run `python3 tools/check.py`.

## Page header (required, exactly this shape)

```markdown
# Lab 3 · The Double Refund

> *One-sentence tagline in the theme's voice. Shown under the title.*

| | |
|---|---|
| **Time** | 75 min |
| **Level** | Intermediate |
| **You need** | The kit with Lab 2 finished |
| **You'll leave with** | A payment step that is safe to repeat |
```

The table becomes chips in the masthead.  The lab timer and the route strip come from `tools/build.mjs` (LABS list), so the **Time** row must match it.

## Story beat (opens every lab; one per lab)

```markdown
> [!STORY] Marisol Vega · Guest Services
> "She got her money. Then she got it again. She says thank you."
```

Cast: Marisol Vega (Guest Services), Dex Okafor (platform lead), June Halloway (finance), Tobias Wren (security), Nana Osei (park director). All fictional.

## Overview (after the story; one per lab)

```markdown
> [!OVERVIEW]
> You build X, prove it with Y, and break it on purpose with Z.
>
> New ideas: idempotency key, uncertain state
```

The `New ideas:` line becomes chips. Each listed idea must get a `[!CONCEPT]` box in the step where it first appears.

## Parts and steps

```markdown
## Part 1 · Build the flow

### 1.1 · Watch the money leave twice {5 min}
### 1.4 · Add a second approver {stretch}
### 3.2 · Watch computer use drive a browser {demo 10 min}
```

- `##` = a Part (goes in the page's table of contents). `###` with `{N min}` = a step with a minute chip.
- **The `{N min}` and `{demo N min}` chips in a lab must add up to the lab's Time.** `{stretch}` steps don't count. `check.py` enforces this.
- Number steps `Part.Step` (1.1, 1.2 …). The step id becomes `#step-1-1`.

## Inside a step

```markdown
Run `python park.py run lost`.

**You should see:** two lines for the same order in the **paid** column.

**Why:** the first payment went through. Only the answer was lost.
```

- UI labels in **bold**, commands and file names in `code`.
- One **You should see:** per step, naming the exact text or screen element. **Expected:** for exact output. **Why:** one or two sentences.

## Callouts (GitHub-alert syntax; title optional after the tag)

```markdown
> [!CONCEPT] Idempotency key
> A name you give to one intended action. Send it with every try. The other side does the work once and repeats its first answer after that.

> [!PREDICT]
> How many payments will the ledger show after three tries? Decide, then run it.

> [!PROVED]
> Three tries, one payment. The key made the retry safe.

> [!BLOCKED]
> If port 8790 is busy, run `python park.py start --port 8791`.

> [!ATWORK]
> One per lab. A sourced fact or a sentence they can use at work on Monday.
```

Also: `[!NOTE]`, `[!TIP]`, `[!IMPORTANT]`, `[!WARNING]`, `[!CAUTION]`. At most one callout per step besides the concept box. `[!CONCEPT]` boxes stay under 120 words with one concrete example from the lab.

## Quick check (one per Part, right after its key action)

````markdown
```quickcheck
Why did the second try not pay again?
- TokenBooth noticed the same amount :: Two honest refunds can have the same amount.
+ It had seen the key before :: Right. The key names the intention (step 2.1).
- The first payment had failed :: The ledger shows that it settled (step 1.2).
```
````

First line = the question. `+` = correct, `-` = wrong; text after ` :: ` = the feedback shown after a click. Three options. Vary the correct position. Feedback names the step that teaches it.

## Quiz (four questions at the end of the lab)

````markdown
```quiz
1. Question one?
- wrong option :: why
+ right option :: why
- wrong option :: why
- wrong option :: why

2. Question two?
...
```
````

Blank line between questions. Four options each. Test a decision the learner will face at work, not recall of a label.

## Hints, challenges, solutions

```markdown
### Challenge A · Think: why did the second run fail?

The task in one or two sentences. Acceptance: exact, checkable.

<details><summary>Hint 1 · where to look</summary>

Text (blank lines around Markdown inside details).

</details>
<details><summary>Hint 2 · what to compare</summary>…</details>
<details><summary>Hint 3 · the nudge</summary>…</details>
<details><summary>Solution</summary>…</details>
```

`### Challenge A` / `### Challenge B` headings get the hazard-stripe style. Summaries containing "Hint" render amber, "Solution" green. Hint 3 never gives the answer. Never nest `<details>`.

## Checkpoint (end of a Part, optional)

```markdown
> [!CHECKPOINT]
> - [ ] `check 3` is green
> - [ ] The ledger shows one payment per order
```

Checkboxes are clickable and saved in the browser.

## Takeaways (required; reaching it marks the lab done)

```markdown
## Key takeaways

> [!TAKEAWAYS]
> - **A timeout is a question.** Look before you pay again.
> - …
```

## Images

```markdown
![Alt text](images/shots/lab05-saved.webp "Caption: what is marked, in one sentence.")
![Alt text](images/diagrams/lab03-lost-answer.svg "Caption.")
```

`images/shots/` get a dark monitor bezel and click-to-zoom; `images/diagrams/` render plain. Only real screenshots in `shots/`.

## Next line

End every lab with `**Next:** Lab N · Title, one line on what it adds.` The pager is automatic.
