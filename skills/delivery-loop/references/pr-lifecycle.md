# PR lifecycle: waiting, merging, cleanup

Read after the first push of a wave (team mode).

## Waiting on the wave's PRs
After pushing, the lead runs `doctrine-wait-pr` on every open PR of the wave, in the
background, and acts on each line it prints:
- CHECK_FAILED: resume the slice's implementer with the failure.
- CONFLICT: rebase (standard tier, the merge rules below).
- REVIEW: `delivery-doctrine:review-feedback`; review bots count, so expect one after a push. Beside
  another event it may not have settled: expect more comments after the restart.
- GREEN: no action; the wave gate summary never waits for it. Its note gives the review decision and the
  unresolved threads; report those as they are, never guess approval. The waiter merges
  nothing. NO_CHECKS: the repository has no CI for it; treat it as green.
- DEQUEUED or AUTO_MERGE_OFF: read why on the PR before re-enabling anything.
- MERGED: cleanup (below). CLOSED: ask the user.
- TIMEOUT (exit 3): restart once, then ask. Exit 4: check `gh auth status` and the PR.

Then it starts the waiter again on the PRs still open, with `--skip-green` so a PR already
green does not wake it again. The waiter keeps running while the wave gate summary is out;
what it reports after the summary reaches the user as a short follow-up naming the PR, above the
line for each open question.

## Merging (after the wave gate's go-ahead)
Merge each PR once mergeable under the house rules (checks, approvals: the repository
profile, or ask) with every thread resolved, waiting through `doctrine-wait-pr` (auto-merge
where the repository allows it and the house rules do). Enqueue at once the PRs the wave
table does not order; an ordered one waits for what it follows or its release check
(`doctrine-wait-run <tag or merge commit>`, in the background; HELD goes to the user, and the
waiter starts again once they have approved it). Rebase
only a PR that conflicts (standard tier); regenerate generated files, never hand-merge.

## Cleanup, after each merge
`git worktree remove <path>`, `git worktree prune`, then `git branch -d` after a merge-commit
merge, or `git branch -D` after a squash or rebase merge (`-d` refuses those) once
`gh pr view <n> --json state` says MERGED. A refused removal means files exist only there:
list them (`git -C <path> status --porcelain`) and ask. Any other `--force` or `-D` only when
the user asked to discard the work.
