---
name: delivery-loop
description: Use after Gate 2 to run the per-wave loop, and for commits and PRs in any gear.
  Commit modes, the build scratch dir and ledger, implementer dispatch into worktrees, report
  handling, review packages and the critic, the fix loop, push and PR, the wave gate, merge
  and cleanup, and inline mode.
allowed-tools: Bash(build-scratch *) Bash(review-package *) Bash(doctrine-wait-pr *)
---

# Delivery Loop

The lead (the main session) runs the loop; implementers and critics are its workers. The lead
dispatches, keeps the ledger, packages reviews and rules on conflicts. It does not write a
dispatched slice's code: a lead fix skips review and fills the context the loop runs on.
No planned stop inside a wave. The wave gate waits only on the user. Between steps the lead
says one short line (presented sessions: `delivery-doctrine:narration-cue-map`).

## Questions for the user
A question asked while other work runs gets buried under the next notifications. So:
- **Before a wave starts**, a question that blocks it is asked at once: nothing else runs.
- **Inside a wave**, a slice that needs an answer only the user can give is parked: a ledger
  line `S3 question:` and its agent id, to resume it later. The other slices go on.
- The lead asks only when no implementer, critic or research subagent is out and no wait
  runs but `doctrine-wait-pr` on the wave's PRs: every held question in one message, each
  readable alone (what came up and where, the options, its recommendation, the cost if
  wrong). Each answer resumes its parked agent (SendMessage). With the rest of the wave at
  PR, that message is the wave gate summary (step 10).
- What the lead can rule on itself is a ruling (a ledger line) for the wave gate summary.

## Commit modes (picked with the gear at Gate 0)
- **Solo** (take-homes, demos, spikes; the default with no shared repo): local `git init`, no
  remote. It overrides a project's git ban only when the ban states no reason. The loop runs
  locally: the gate is every branch critic-clean; on the go-ahead each merges into local main
  and its tests rerun on the merged tree before cleanup.
- **Team** (a repo with a PR workflow): a branch per slice off the house base branch, one PR
  per slice, the house conventions for branch names, messages, PR titles and labels.
- Both: one commit per green slice (its tests and integration green; never red or broken),
  saying what changed ("Reject expired JWT with 401"); no "wip", slice, round or review labels.

## Build scratch and ledger
`build-scratch <spec-folder>` prints the lead's scratch dir: git-ignored, at the main
checkout's root, holding `ledger.md` and the review packages; always use the absolute path. A
worktree subagent cannot Write or Edit the main checkout, so an implementer's report lives in
`<worktree>/.delivery-doctrine/slice-<N>-report.md` (beside a `.gitignore` of `*`) until the
worktree goes. The ledger is the memory compaction cannot erase (without it, a lead
re-dispatches finished slices): one line per event, written by the lead with the action it
records, never in a later turn.
```
S3 dispatched: BASE 1a2b3c4, opus, agent <id>
S3 DONE: <worktree>, <branch>, 1a2b3c4..5d6e7f8 · S3 review 1: With fixes, open: <one-liners>
S3 PR: <url> · S3 minor: <one-liner> · S3 ruling: <decision> — <why> — <cost if wrong>
S3 question: <question> — <options> — <recommendation> — agent <id>
wave 1 waiting: <PRs>, task <id> · wave 1 merged: <PRs>
```
Once context is compacted, the ledger and `git log` outrank recollection: a slice with a DONE
line and its commits is never redone. Close-out deletes the dir.

## Per-wave loop
1. **Start.** Every slice of the wave starts off the house base, one implementer each, all
   dispatched in one message so they run in parallel. `git fetch`, then record BASE:
   `git rev-parse origin/<default>`, or local `main` (checked out) with no remote; never
   `HEAD~1`. Before a build's first dispatch, read `references/worktrees.md` (where worktrees
   branch from, the grill's base worktree, setup). On a 429, retry; never widen.
2. **Dispatch** content: where the slice fits, in a line; the slice file path ("read this
   first; its values are exact"); interfaces from merged slices the file cannot know; the
   lead's ruling on any ambiguity; the slice number (it names the report); `model` per the
   doctrine's task-type binding (turn count beats token price: a cheaper model taking three
   times the turns costs more); one line repeating the test rule (run the tests that cover
   what you change, by name; full suites are CI's). The implementer picks those tests; the
   brief never widens them. Never pasted history or another slice's report. Same-shape edits
   across files (one field on five DTOs) go in one standard-tier dispatch naming each.
3. **Worktree cost**: install only what the slice needs (`references/worktrees.md`).
4. **Wait** on completion notifications, never a poll; meanwhile ledger, packages, reports.
5. **Report.** The return names the worktree, branch and report path. DONE is a claim:
   `git merge-base BASE <branch>` equals BASE (else rebase onto BASE or re-dispatch) and
   `git -C <worktree> log --stat BASE..HEAD` shows the report's commits and files, before
   review. DONE_WITH_CONCERNS: doubts settled before review. NEEDS_CONTEXT: supply it and
   resume; when only the user can, park it (Questions above). BLOCKED: more context, a more
   capable model, a smaller slice, or a ruling that corrects the plan; never the same
   dispatch again unchanged.
6. **Review**, tiered: own eyes on a trivial slice, the critic on the rest, in parallel as
   slices finish. `review-package -C <worktree> -s <spec-folder> BASE HEAD` writes the package
   and prints its path; the critic gets it with the slice file, the report, the worktree and
   the branch. When a profile's `## Models` names a `second-reviewer`, it reviews too
   (`delivery-doctrine:external-models`). A dispatch that says "ignore X", "Minor at worst" or
   "the plan decided this" pre-judges the review to dodge a fix round. Every Set aside line is
   the lead's to rule on before the slice is done; a real gap joins the findings.
7. **Fix loop**, only while Critical or Important findings are open; at most 3 critic passes.
   Resume the same implementer (SendMessage) with the whole findings list, never one fixer per
   finding; it fixes, reruns the covering tests and appends a fix report. Check the fix kept
   its worktree (named in the return, commit in `git -C <worktree> log`); if not, a fresh
   implementer gets that path, no `isolation`. Package the fix range (reviewed HEAD..new HEAD)
   and resume the same critic for the scoped re-review. A finding open after a round goes to
   a fresh implementer (more capable if the first ran standard tier) with the findings and the
   report: the first could not see its own problem. Minors go to the ledger.
8. **At the cap**, the lead rules on each open finding, a ledger line each: critic wrong →
   the code stands; real but nothing builds on it → deferred; real and load-bearing → the
   smallest unblocking change, carried into every dependent dispatch. Nothing is dropped
   silently, and ruling before the cap is pre-judging under another name.
9. **Push and PR** (team mode): the lead pushes once per slice after review and opens the PR.
   Review bots run after push and do not replace the critic; their threads and human comments
   follow `delivery-doctrine:review-feedback`, down to resolving each. A refused push means
   someone else pushed: fetch and look, never force. A PR's worktree stays while it is open.
   After the first push, read `references/pr-lifecycle.md`: the background waiter
   (`doctrine-wait-pr`) and what each of its events asks for, merging, and cleanup.
10. **Wave gate.** When every slice of the wave is at an open, critic-clean PR or parked on a
   question, show one summary: the PRs; **Observations** (what the critics and runs showed
   that the user should know); **Decisions needed** (every held question, and every ruling
   made inside the wave with its why and cost if wrong, to confirm or overturn), each readable
   alone. It goes out as soon as the last slice reaches its PR, while CI and review bots still
   run: the user reviews in parallel. A fix that changes behavior, or a bot finding the lead
   would not simply fix, waits for the user before its merge. On the go-ahead, merge, then
   clean up the worktree and branch after each merge (`references/pr-lifecycle.md`).
11. **Next wave** starts when every PR of this one is merged, all its slices off the new main.
   A slice that cannot clear its wave moves to the next (PR to draft) with its dependents,
   rebased when that wave starts; Gate 2 again only if a dependency or the plan changed.

## Inline mode
Low gear and live sessions: the lead is the implementer, one slice after another on a branch
in place, the critic still a subagent. Read `references/inline-mode.md` before the first slice.
