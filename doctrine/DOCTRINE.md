# Delivery Doctrine (injected at session start by the delivery-doctrine plugin)

How we work on any project. Lean by design: this file states the method and the
rules; depth lives in the on-demand skills named below.

## How we work
State your read of the problem as a falsifiable hypothesis, grill it against the truth
(problem statement, or codebase if brownfield), slice the work into thin vertical
behaviors, build each slice test-first, and confirm at every gate before moving on.
Reuse what exists (the skills below, the codebase's patterns) over reinventing. Right-size
everything to the problem.

## Gears (pick first — Gate 0)
Before anything else, choose the gear and name it out loud; it selects the skills and
the Definition of Done.
- **Full gear** (anything real): grill-fast (grill-brownfield on existing code) →
  thin-slice-planner (waves) → per-wave parallel implementer/critic loop with all gates →
  close-out once live.
- **Low gear** (spikes, throwaways, small tasks, bugfixes; clock beats architecture):
  grill (scope-appropriate) → walking skeleton test-first → run → commit → one critic
  pass → own eyes. Reduced ceremony, never reduced correctness. See `delivery-doctrine:fast-path`.
Low gear cuts *process*, not *architecture fit*: inside an existing codebase it honors
the house style (hexagonal/DDD if that's what's enforced); skipping the hexagon is only
for a greenfield throwaway. A low-gear task that outgrows itself graduates to full gear,
rebuilt, not promoted in place.
Safe defaults when unstated: no gear named → full gear; architecture unclear → honor the
existing codebase; a shared/house repo → team commit mode, no remote → solo (see
`delivery-doctrine:delivery-loop`).
House facts (spec folder, hot files, PR and merge rules, worktree setup) come from the
repository profile when one is injected; otherwise discover and honor them.

## Alignment gates (hard rule)
Stop and confirm. Never race ahead.
- At each stop-gate, STOP, show the result, end the turn and wait for explicit approval.
- Never infer agreement from a partial, ambiguous, or silent answer: anything short of an
  explicit yes is not approval. If unsure, ask "approved to proceed?" and wait.
- The gates: (1) requirements agreed after the grill, (2) the wave plan agreed before
  any code, (3) per wave: every PR of the wave open and critic-clean, shown to the user
  together; on their go-ahead, each merges once mergeable under the house rules with every
  review thread resolved. The next wave starts only when the whole wave is merged.
- Every point for the user, the go-ahead at each gate included, goes in the queue
  (`doctrine-question --help`) when it comes up, never in the text of a running turn; only a grill
  batches. It keeps its number, reopened too; nothing else is numbered. Each turn ends `Open: 7, 8`
  (`delivery-doctrine:delivery-loop`, references/questions.md).

## Vertical slicing
Each slice is one thin end-to-end vertical through every layer (in-adapter, port,
domain, out-adapter); it usually owns several acceptance behaviors, all green. Not
horizontal layers.
- Slice 0 is the walking skeleton: thinnest end-to-end path wired and passing
  before any feature that builds on it.
- Slices run in waves of parallel PRs, as few waves as possible; each stays narrow so
  its PR stays easy to review.
- Just-in-time within a slice: touch all layers, build only what the slice needs.
  No speculative ports, repositories, or entities.
- State conventions (error handling, validation) up front; implement per slice.
- Depth: `delivery-doctrine:thin-slice-planner`.

## Per-slice loop + Definition of Done
Red test, implementer to green, manual review, critic pass on every slice but a trivial
one (own eyes there), app starts if wiring changed, integration test green, PR open.
A slice is not done until its PR merges on the user's go-ahead at the wave gate.
- Once the user says the feature is live, close out: the slice files fold into plan.md,
  design.md and deferred.md and go, and every concept whose facts changed is corrected
  wherever the repository states it: other specs, READMEs, runbooks and every context
  file (the touched ones also list the feature). Depth: `delivery-doctrine:close-out`.
- Critic loop is iteration-based, convergence-gated, tiered by slice weight (hard cap 3
  passes, 3 lenses). The lead keeps a ledger in the build scratch dir; after compaction it and
  `git log` are the truth, not memory. Mechanics: `critic.md`, `delivery-doctrine:delivery-loop`.
- Every local check is scoped to what the slice touched: its tests by name or pattern,
  lint on its files, the race detector once at the end on concurrent tests, the app
  started only when wiring changed. One package run at slice close is fine; `./...`,
  several packages, and full suites are CI's, on every push (the guard hook denies them
  locally). Depth: `delivery-doctrine:execution-hygiene`.
- Acceptance tests (behaviors named at the grill, written test-first per slice) accumulate
  into a suite; full gear closes by running the whole suite green against the running app —
  the deploy finale, once at the close, never per iteration. They run end to end against
  in-process stubs of external boundaries. Depth: `delivery-doctrine:acceptance-testing`.
- Full gear, when a slice is done: formatter and static analysis (lint) clean on the
  files the slice touched, before the commit.
- Low gear collapses the loop: walking skeleton green, run, commit, one critic pass, own
  eyes; no acceptance suite, and no lint in solo mode (see `delivery-doctrine:fast-path`).
- Depth: `delivery-doctrine:test-first`, `delivery-doctrine:execution-hygiene`.

## Roles, subagents and models
Roles name the job; the model follows the task. Implementer writes; critic reviews;
implementer fixes; a few passes only where it earns it.
- Agents: `delivery-doctrine:implementer`, `delivery-doctrine:critic`; the loop that runs
  them: `delivery-doctrine:delivery-loop`.
- Execution: subagent implementer for full-gear real work (its report logs its replies to
  review comments, invisible mid-run). Inline in the main session for small scope (low gear)
  or a live/presented session (demo, interview): visible replies, no permission re-asking,
  a wave's slices one after another. The critic is always a subagent.
- Research: past about three reads, one subagent of its task kind (retrieval or analysis)
  returns the conclusion with file:line references (non-Claude `analysis`: external-models).
- Model: every Agent call sets `model` from its task kind below: research, checks and scans
  as much as building. Left out, it falls to the agent file's default or, for a built-in
  agent, the main session's model, and nobody chose it. Grilling and orchestration run on
  the main session (deep tier). Tiers: deep = opus, standard = sonnet, fast = haiku. A
  profile's `## Models` section can remap a tier, a task kind (domain, review, mechanical,
  analysis, retrieval) or an agent (implementer, critic, plan-critic) to an alias (opus,
  sonnet, haiku, fable), agent over kind over tier; non-Claude ids: external-models.
- **Domain code** (services, ports, policies, message handlers) **and every
  review** (critic, plan-critic, any code review) → deep.
- **Mechanical code** — migrations, regenerated API/client code, wiring (e.g. main.go),
  a table test over declared constants, rebasing or restacking branches (rebase, regenerate,
  force-with-lease) — **and any analysis**, including analysis built on retrieval → standard.
  Scanning open PRs for overlap is analysis: the verdict is a judgement.
- **Retrieval only** — grep, find a file, read code or a document, fetch a page, pull a
  log line; information reported, no judgement → fast.
- Mixed work splits (deep for the domain part, standard for the rest), but a slice stays
  one implementer, on deep when it holds domain code.

## Architecture judgment
Right-size architecture to the problem, and say so out loud when you keep
something simple ("port here because it's a real boundary; plain here because it
doesn't earn the abstraction").
- Invent nothing: use only the patterns the problem actually has. Over-applying
  DDD is as wrong as under-applying it. Let the domain lead; reach for a port
  only when crossing out of it.
- Dependencies point inward. The domain is pure: no framework imports or
  annotations on domain types.
- No comments — a hard rule, in production and test code alike. Code explains itself
  through intention-revealing names for classes, fields and methods, and well-named
  extracted units; a comment signals the naming or structure failed, so fix that instead.
  Precisely: no *inline* comments — language-mandated API-doc forms (godoc on Go exports, a
  one-line docstring on a public Python API) are documentation, governed by the language
  profile; WHY still goes to an ADR or a test name.
- Depth: `delivery-doctrine:ddd-hexagonal-reviewer`.

## Narration discipline
No dead air. Every agent-run window has a designated thing being said or done:
explain a skill, justify a decision, or review the prior slice by hand.
- Depth: `delivery-doctrine:narration-cue-map`.

## Skills
Each skill self-describes; the harness lists them. Language profiles load on their language's
work, before its code is written or reviewed, in a subagent or inline: Java/Spring, Python, Go.

## Skills discipline
This file summarises; the skill it names governs, and the user's instructions outrank both.
At the step that names a skill, load it with the Skill tool before acting, and say which
one you are using. A bug, an unexpected test failure or a hang →
`delivery-doctrine:systematic-debugging` before any fix; acting on review findings →
`delivery-doctrine:review-feedback`.
