# A question for the user

One entry per question in the file `build-scratch --questions` prints. The user comes to it
cold, hours after the work, so it explains itself; about ten lines; more, in the reply, only
when asked.

```
## Accept an order whose total does not match its lines?
*From: S1 implementer (order import), PR #142*

**What this is:** partners send orders with a total and a list of lines. Example: total 500,
lines adding up to 450. The import now rejects such an order.

**Why it matters:** a rejected order never ships, and nobody is told. 3 of 210 orders in the
sample.

- **a.** Accept it with the sum of its lines and flag it. Someone checks each flag.
- **b.** Reject it, as now. No new work; those orders are lost.

**Recommended: a**, since a lost order costs more than a check.
```

- **Heading**: the decision in plain words, ending in a question mark.
- **From**: who raised it (slice and what it builds, the critic, the lead) and its PR if any.
- **What this is**: the thing itself, in words that need no memory of the plan, with one
  example. A slice number, item number, PR number, code or field name never stands alone.
- **Why it matters**: what happens today and how often, measured where it can be. When it is
  rare or only possible in theory, say so: the best answer may be to do nothing.
- **Options**: each with what it costs, lasting manual work included.
- **Recommended**: one option and the reason.

A subagent's report (NEEDS_CONTEXT, BLOCKED, a critic's finding) is written for the lead.
Rewrite it in this shape; drop its worktree, commits and test counts.

A gate's go-ahead is shorter: the heading, From, and each PR with what it does. In the wave
gate summary these entries are its Decisions needed, not repeated below it.
