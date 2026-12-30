---
name: close-out
description: Use when the user says a full-gear feature is live. Folds the slice files
  into plan.md, design.md and deferred.md, deletes the slice files, fact-checks the three,
  corrects every concept whose facts the build changed wherever the repository states it
  (other specs, READMEs, runbooks, every context file, not only the touched contexts'),
  gives each concept one source, records a concept whose design still spans specs as
  deferred work, lists the feature in the touched contexts' context files, and keeps every
  file it changes short. One docs PR that opens with what needs the user.
allowed-tools: Bash(doctrine-question *)
---

# Close-out

Slice files are build notes. Once the feature is live they are deleted, and the three
lasting docs are left accurate, without repetition, and short. Every line in them passes one
test: it is true now and helps a reader of the live system. How the build went (what was
planned, what ran once, which PR did what) is history; git and the PRs keep it. Trigger: the
user says the feature is live; never run it unprompted. The three docs are not the whole job:
the build also changed facts that other docs state, and close-out corrects each such concept
everywhere the repository states it.

## The three docs
- **plan.md**: a Status line (what is live, what is not) and the requirements, stated as
  current behavior. The grill's acceptance behaviors become rules of the live system,
  grouped by concept and unnumbered; the acceptance tests hold the scenarios. Any decisions
  move to design.md. No slice numbers, PR links, departures, run logs or check lists.
- **design.md**: how it works now: decisions, constraints, verified facts, how to run
  and operate it. A departure from the plan becomes the current fact here, or nothing.
- **deferred.md**: what was not built, each with where it would slot in and any open
  question.

## Steps
1. **Consolidate.** Read slices.md and slices/*.md against the three docs. Most of it is
   already there. Move only what the docs lack and still matters after launch: a
   decision, a constraint, a verified fact, a deferral, an operational step. Copy
   nothing by default. Drop one-off build steps (a slice's manual test plan, its "done
   when", a check list from the build, even one that sat in plan.md), slice numbers, PR
   links, branch names, the wave table's merge order and one-off runs.
2. **Unshipped work.** A slice that never merged, or went to another project, goes into
   deferred.md, or into the receiving spec with a pointer left behind.
3. **Delete.** `git rm -r` slices/ and slices.md. Search the repository for links to them
   and point each at the doc that now holds the fact. Other files in the folder (grill
   logs, research) stay. Remove the build's git-ignored scratch dir too (ledger, review
   packages): `rm -r` the path that `build-scratch <spec-folder>` prints, then
   `git worktree prune`. First settle this feature's points still open in the session's
   queue: each is answered or, on the user's word, goes to deferred.md and is closed as
   deferred. Then `doctrine-question clear` drops the settled points (a grill still running is
   consolidated first); other open points and the numbering stay.
4. **Fact-check, deduplicate, tighten.** Check every claim in the three docs against the
   merged code and the PRs, and the Status line against the release state; correct each to
   what is true. Say each fact once, in the doc it belongs to; replace repeats with a pointer
   or delete them. A fact an older live spec owns and this build did not change is not
   restated: one clause and a pointer. Cut anything that no longer helps a reader of the
   live system. `grep -nE '\bS[0-9]+\b|#[0-9]+|planned'` on the three docs finds history
   left behind.
5. **Every concept whose facts changed.** From the feature's merged PRs and design.md's
   decisions, verified facts and departures, list each concept the build changed or showed a
   doc states wrongly: events, endpoints, tables, columns, flags, config keys, states, commands,
   domain terms, owners, flows, limits. For each: the fact before and after, and every name it
   goes by in code and in prose, old and new. For each name, and for the old fact's
   distinctive value (a number, a service or queue name), run
   `git grep -n <name> -- . ':!<spec folder>'`: that reaches other specs, READMEs, runbooks
   and every context file, not only those of the contexts the feature touched. Fix each line
   that is no longer true, in this PR, so every doc states the same fact; change only those
   lines. A file another team owns is fixed the same way. One concept, one source: a line
   that mentions the fact in passing now gives the new one in a clause and points to its
   home: the doc that owns the concept and states its current design (an ADR for a
   decision), else this spec's design.md. The build changed a detail of a concept an older
   spec owns: correct the fact there; it stays the home. The build replaced the design an
   older spec's section or an ADR describes: the home is this spec's design.md, and that
   section or ADR keeps its text under a top line `Superseded by <path>`; the older spec's
   Status line names the superseded section. A spec still in delivery (slices/ present,
   perhaps abandoned) is marked only on the user's yes.
   A line you cannot settle goes to the user. The PR description carries the list: each
   concept, what changed, the files fixed.
6. **A concept in more than one place.** A concept from step 5 whose current design is told
   in two or more live specs is a leak: it is part of a larger concept and belongs inside
   it, or a concept of its own waiting to be separated. Settling it is its own grill and
   design task (which may move specs and fix every link to them), never this PR, even on a
   yes. Until then each spec's design.md states only the part it owns and points to the
   other for the rest. Record it in the deferred.md of every spec involved: the
   concept, where it lives now, the question to settle.
7. **Update the context files.** For each bounded context the feature touched, update its
   context file (shape and file choice: grill-brownfield's CONTEXT-FILE.md; create it if
   missing): the feature's line under Features (live, spec path in backticks), the domain
   terms design.md recorded during the grill, and any invariant or boundary the feature
   added; remove those terms from design.md once they are there. Only what an agent
   changing that package must not miss; depth stays in the spec docs. Beyond this and step
   5's fixes, change nothing in the file without the user's yes. A CLAUDE.md with content of
   its own is proposed for moving into AGENTS.md (CONTEXT-FILE.md, Which file).
8. **Size.** Keep the three docs and the context files you changed as short as their
   content allows: every line is read on each load, and a context file is followed less
   reliably as it grows. Apply the limits the house rules, the repository profile or a
   lint config set; without them, current best practice (Claude Code's guidance puts
   instruction files under about 200 lines). Too long: cut, and move depth down (context
   file → design.md), never up. A trim of text the feature did not add is proposed in the
   PR and applied only on the user's yes.
9. **Verify.** A fresh reviewer, given the test above, checks the three docs against the code
   and the deleted slice files (from git history): no fact of the live system lost, no history
   kept, nothing stale, nothing said twice (a step 6 entry in each spec involved is not a
   repeat); the context files true and within size; and,
   with the concept list from step 5, no doc elsewhere still states an old fact (a
   `Superseded by` line counts as fixed). Fix its findings; at most two review rounds.
10. **Ship.** One docs PR, merged on the same rule as a wave: the user's go-ahead,
   mergeable under the house rules, every review thread resolved. Its description opens with
   what needs the user, each item with a recommendation: lines not settled, concepts in more
   than one place (whether to open the design task), instruction files to merge, specs in
   delivery to mark, trims proposed.
   When the PR opens, check plan.md's Status line against the release state again: a flag
   flip or deploy while the PR was written makes it stale.

## Models
Consolidate and fact-check are analysis → standard tier. The verify review → deep tier.
