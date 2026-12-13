# Worktrees: base, setup, cost

Read before the first dispatch of a build.

## Where a slice's worktree branches from
- BASE is recorded as the loop's step 1 says.
- `isolation: worktree` branches from origin/HEAD (fetched when stale; local HEAD with no
  remote or `worktree.baseRef: "head"`).
- For another house base or a profile-named location: `git worktree add <ignored path>
  -b <branch> BASE`, dispatched with that path and no `isolation`.

## The grill's base worktree
When slices.md names a grill base that is the `base` worktree under the scratch dir (not
`in place`), `git worktree remove` it at the first wave. At the first wave only, if BASE is
past its sha, `git log --oneline <sha>..BASE -- <the slices' Touches>` says what moved; tell
the user when it touches the plan.

## What a fresh worktree lacks
A fresh worktree has no installed dependencies; install only what the slice's stack needs.
Before a repo's first wave, confirm tests run concurrently from separate worktrees (shared
test database, fixed ports); if not, give each its own database or port, or verify those
slices one at a time. The app runs in a wave only on per-worktree ports; otherwise the lead
starts it after merge.
