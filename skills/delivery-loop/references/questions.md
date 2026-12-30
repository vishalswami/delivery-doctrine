# Points for the user

A point is a question, a decision or a discussion that needs the user. They come to it cold, hours
after the work, so it explains itself; about ten lines; more, in the reply, only when asked. The
user reads it in the panel beside the conversation; without one, in the message.
`doctrine-question` keeps the points and their numbers in the file `build-scratch --questions`
prints. Never edit that file by hand. Outside a git repository the script refuses: number the
points in the chat by the same rules.

## The queue
- **What goes in**: grill questions, slice questions, gate go-aheads. Not a passing clarification,
  and not what the lead can rule on: a ruling is listed in the summary, and the user can open it as
  a point.
- **New**: add it in the turn it comes up. The script prints the number, and says whether the
  message must write the point out too (no panel) or not. The message itself holds the reply: what
  was agreed, found or done. It ends with one line naming every open point, `Open: 7, 8`. "Show 7"
  gets one in full. A model turn is the only real cost here, so one call does several, joined with
  `&&`, beside the turn's other tool calls:
  ```
  doctrine-question add "<heading>" <<'BODY' && doctrine-question close 6 "yes, S3 first"
  <body>
  BODY
  ```
  In this order, a body that the script refuses stops the rest, and the whole call can run again.
- **Already answered**: a settled point is not asked again unless the facts changed; then `revise
  7` opens it again under its number, saying what changed. Your context holds the answers; after a
  compaction, read the list under Closed once before the next new point, not before each one.
- **Only in the queue**: no question in the short lines between tool calls, in an explanation or in
  a subagent's relayed report. Collect them and add them.
- **Research** the user asked for on 7 keeps 7 open. Its result goes in the message, and in a file
  in the scratch dir, since later messages push it off the screen; `revise 7` gets a summary of two
  or three sentences, that file's path, what is left to decide, if only "close it?", and
  Recommended.
- **Their answer** comes by number, however it is separated: "1 yes 2 explain more", a line each,
  dots between. A number starts a point when it is open, settled or the next free one, and it reads
  as one: in "2 30 days" the 30 is the answer. Take each on its own. A clear one closes it (`close
  7 "<the decision in words>"`, never only the option's letter: the options go with it). "Explain",
  "research this", a condition or half an answer keeps it open: `revise 7`, its new body with **You
  said:**, **New since then:** and **Recommended: ...**, and only that is shown. An answer without
  a number counts when one point is open or it plainly fits one; otherwise ask.
- **A settled number** ("2 yes but also a cloud way") takes that point up again: `revise 2` in the
  same turn, before any research, whatever else is open. Never a new number for it, and never only
  a reply in the chat.
- **No other numbers**: nothing else in a message is numbered, in any section, whether or not a
  point is open. Use bullets, so that "2 yes" can mean only one thing. Several things to settle are
  several points.
- **A gate** closes only on a yes that is plainly about it, and covers the PRs it listed.
- **Split**: the original keeps its number, the new decision gets its own. **Merge**: close one
  with "merged into 7".
- **Opened by the user** ("12 why ...", or a new subject with no number): `add` it, with your
  answer and what is left to decide as the body. If 12 was just taken, say which number it got. It
  closes when they are satisfied.
- **A grill** branches: a follow-up on 3 stays 3, a new decision it uncovers gets its own number.
  When nothing is left open, consolidate before Gate 1: read the Closed list, merge the answers by
  topic into requirements and acceptance behaviors, let a later answer override an earlier one it
  contradicts (say so, and correct what was already written from it), and slice from that, never
  point by point. Point numbers stay out of the spec files.
- **Ending**: a point still open when a feature or the session ends is never dropped: show it, and
  close it only on an answer or on the user's word to defer it. Close-out then clears the settled
  points and the numbering goes on. When the user means, in whatever words, that this session is
  over for good, not just the feature: `doctrine-question end`. When unsure, leave it: the
  numbering just goes on.
- The guard reads the whole command, so a heading, body or answer that quotes a command it blocks
  is refused: describe the command in words.

## The shape
The body is everything below the heading. The script refuses one without From or Recommended, with
numbered lines, with options that are not bullets, with parts not separated by a blank line, or
with a paragraph over 320 characters.
```
## Accept an order whose total does not match its lines?
*From: S1 implementer (order import), PR #142*

**What this is:** partners send orders with a total and a list of lines. Example: total 500, lines
adding up to 450. The import now rejects such an order.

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
Rewrite it in this shape; drop its worktree, commits and test counts. A grill question can be
shorter: the heading, From, the options and the recommendation.

A gate's go-ahead is shorter: the heading, From, each PR with what it does, and Recommended.
