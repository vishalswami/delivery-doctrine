# Commit modes (picked with the gear at Gate 0)

- **Solo** (take-homes, demos, spikes; the default with no shared repo): local `git init`, no
  remote. It overrides a project's git ban only when the ban states no reason. The loop runs
  locally: the gate is every branch critic-clean; on the go-ahead each merges into local main
  and its tests rerun on the merged tree before cleanup.
- **Team** (a repo with a PR workflow): a branch per slice off the house base branch, one PR
  per slice, the house conventions for branch names, messages, PR titles and labels.
- Both: one commit per green slice (its tests and integration green; never red or broken),
  saying what changed ("Reject expired JWT with 401"); no "wip", slice, round or review labels.
