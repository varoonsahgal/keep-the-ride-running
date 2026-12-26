# Resources

> *Things people left behind, sorted and labelled.*

| | |
|---|---|
| **Checked** | 25 December 2026 |
| **You'll find** | Downloads, a glossary, and the sources behind each lab |

## Downloads

- <a href="downloads/gravity-grove.zip">The lab kit</a>. It keeps working after the course, offline and free.
- [The cheat sheet](handout.html), made for printing.
- [The slides](slides/index.html). Use the arrow keys.

## Glossary

<dl class="glossary">
<dt>Agent</dt><dd>A language model that can call tools in a loop until it has an answer.</dd>
<dt>Alert</dt><dd>A message that interrupts a person because they must act now.</dd>
<dt>Allow-list</dt><dd>A list of what is permitted. Everything else is denied.</dd>
<dt>Approval gate</dt><dd>A step the agent can't pass without a person's yes.</dd>
<dt>Backoff</dt><dd>Waiting longer after each failed try.</dd>
<dt>Canary</dt><dd>A new release for a small share of real users, compared with the old one at the same time.</dd>
<dt>Circuit breaker</dt><dd>A switch that stops all calls to a failing system for a while.</dd>
<dt>Containment</dt><dd>Stopping the damage before you understand it.</dd>
<dt>Deadline</dt><dd>The latest moment for the whole job, all tries and waits included.</dd>
<dt>Drift</dt><dd>Differences between two records that should agree.</dd>
<dt>Durable state</dt><dd>What is still there after the program dies.</dd>
<dt>Expiry</dt><dd>The time after which a permission stops working by itself.</dd>
<dt>Fingerprint</dt><dd>A short code computed from data. Any change gives a different code.</dd>
<dt>Idempotency key</dt><dd>A name for one decision. The other side does the work once, however often it hears that name.</dd>
<dt>Jitter</dt><dd>A random bit of waiting, so that not everybody tries again at the same moment.</dd>
<dt>Least privilege</dt><dd>Only the access the job needs.</dd>
<dt>Ledger</dt><dd>The payment company's own list of what it paid.</dd>
<dt>Load shedding</dt><dd>Turning some work away early so the rest goes well.</dd>
<dt>Operation</dt><dd>Our own record of one action, with its state.</dd>
<dt>Outcome</dt><dd>What changed in the real world, as opposed to what was said.</dd>
<dt>p50, p95</dt><dd>The typical case, and the slow end: 95% are faster.</dd>
<dt>pass^k</dt><dd>How often an agent is right k times in a row.</dd>
<dt>Precision, recall</dt><dd>How many alerts were real. How many real problems were caught.</dd>
<dt>Prompt injection</dt><dd>Text that the agent reads as data and follows as an order.</dd>
<dt>Reconciliation</dt><dd>Comparing two records of the same events and explaining every difference.</dd>
<dt>Release</dt><dd>Model, prompt, policy and tools together, under one number.</dd>
<dt>Regression suite</dt><dd>Fixed cases with known answers, run before every release.</dd>
<dt>Rollback</dt><dd>Putting the previous release back. It doesn't undo what the bad one did.</dd>
<dt>Run budget</dt><dd>The most steps, time and money one conversation may use.</dd>
<dt>Span</dt><dd>One timed step inside a trace.</dd>
<dt>State machine</dt><dd>A fixed list of states and the allowed moves between them.</dd>
<dt>Stop switch</dt><dd>One action, outside the model, that turns off one ability.</dd>
<dt>Trace</dt><dd>The full story of one request, step by step.</dd>
<dt>Uncertain</dt><dd>We asked and don't know the answer yet. A state of its own.</dd>
</dl>

## The sources behind the labs

The research moves quickly. Papers marked *preprint* have not been through peer review. Surveys by vendors measure the vendors' own audience.

| Lab | Read this | Why |
|---|---|---|
| 1 | [False success in agents](https://arxiv.org/abs/2606.09863), preprint 2026 | How often agents report success when the system says otherwise, and why a second model is a weak judge |
| 1, 9 | [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) | Outcome or transcript, balanced cases, pass^k |
| 2 | [OpenTelemetry conventions for generative AI](https://github.com/open-telemetry/semantic-conventions-genai) | Shared names for agent spans. Still in development |
| 3, 10 | [Stripe: idempotent requests](https://docs.stripe.com/api/idempotent_requests) | How a real payment company handles keys |
| 3 | [MCP tool annotations](https://blog.modelcontextprotocol.io/posts/2026-03-16-tool-annotations/) | A tool can hint that it is safe to repeat. A hint isn't a guarantee |
| 4 | [Timeouts, retries and backoff with jitter](https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter) | Why retries in several layers multiply |
| 5, 6 | [LangGraph: interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) | What runs again after a pause |
| 6 | [Approval laundering](https://arxiv.org/abs/2609.38983), draft 2026 | Six ways the action can differ from the approval |
| 7 | [The attacker moves second](https://arxiv.org/abs/2510.09023), preprint 2025 | Twelve defences, tested by attackers who adapt |
| 7 | [Agents Rule of Two](https://ai.meta.com/blog/practical-ai-agent-security/) | A simple test for risky combinations |
| 7 | [OWASP Top 10 for agentic applications](https://genai.owasp.org/top-10-for-agentic-applications-2026/) | A shared vocabulary for your security team |
| 8 | [LangGraph: recursion limit](https://docs.langchain.com/oss/python/langgraph/graph-api) | One framework's default number of steps |
| 11 | [Alerting on service level objectives](https://sre.google/workbook/alerting-on-slos/) | Precision, recall, detection time, and what to do with little traffic |
| 11 | [Silent failures in an agent runtime](https://arxiv.org/abs/2606.14589), preprint 2026 | Eight weeks of failures that looked fine |
| 12 | [Postmortem culture](https://sre.google/sre-book/postmortem-culture/) | How to review an incident without blame |
| All | [State of Agent Engineering](https://www.langchain.com/2026-state-of-agent-engineering), vendor survey | Who has agents in production, and what holds others back |

## Take it to your own agent

The course uses plain Python so that you can see every part. At work you will probably use a framework for some of it.

| You built | Look for this in your tools |
|---|---|
| `outcomes.py` | A check against the system of record, run on real conversations |
| `tracing.py` | Tracing with OpenTelemetry support |
| `payments.py` | Idempotency keys in the API you call |
| `resilience.py` | A retry and circuit breaker library, or your service mesh. Not both |
| `operations.py` | Checkpoints or durable workflows, plus your key |
| `approvals.py` | Human approval steps that carry the exact arguments |
| `guard.py` | Permission checks in the tool layer, using the user's identity |
| `limits.py` | Step, time and spend limits per run |
| `gate.py` | Evaluation in your release pipeline, and staged rollout |
| `reconcile.py` | A scheduled job. You will probably write this one yourself |
| `alerts.py` | Alert rules on outcomes, with a runbook link |
