---
name: fast-path
description: Low-gear delivery for spikes, throwaways, small tasks, and bugfixes where clock beats
  architecture. Walking skeleton test-first with reduced ceremony — one critic pass, no wave-plan
  ceremony. Honors the codebase's existing architecture; skips the hexagon only on a greenfield
  throwaway. Chosen at Gate 0.
allowed-tools: Bash(doctrine-question *)
---

# Fast Path (low gear)

The low gear of the delivery loop, chosen at Gate 0. For spikes, throwaways, small
tasks, and bugfixes where the clock beats architecture. Reduced ceremony, not reduced
correctness.

By default the implementer runs inline in the main session, not as a dispatched
subagent — small scope means no isolation overhead and its replies stay visible (the
doctrine's execution rule; `delivery-doctrine:delivery-loop`, Inline mode).

## The flow
1. **Grill, scope-appropriate**: `delivery-doctrine:grill-fast`, or `delivery-doctrine:grill-brownfield`
   on existing code, even in low gear — a small task shrinks the grill; it does not remove it.
   Lock what's being built, its acceptance check and the walking skeleton in one short point
   (`doctrine-question add`): one approval covers Gates 1 and 2.
2. **Walking skeleton, test-first.** Inline, this session is the implementer, so first load
   the language profile it would: Go → `delivery-doctrine:go-style`, `delivery-doctrine:go-testing`;
   Python → `delivery-doctrine:python-style`, `delivery-doctrine:pytest-testing`; Java →
   `delivery-doctrine:java-domain`, `delivery-doctrine:readable-java-style`, `delivery-doctrine:gwt-testing`,
   and `delivery-doctrine:spring-boot` for a service.
   Then write the failing acceptance test for the thin
   end-to-end thread, then minimal code to green, per `delivery-doctrine:test-first`
   (the loop and the naming); drive the entry point per `delivery-doctrine:acceptance-testing`.
   Name the test `given<Context>_when<Action>_then<Outcome>` — this is quality, not
   ceremony, and is never dropped in low gear. A behavior-y
   camelCase name like `receiptsAddAndSalesRemoveInTimestampOrder` is NOT compliant;
   restructure to
   `given_receipts_and_sales_when_replayed_in_timestamp_order_then_balance_applies_in_order`.
3. **Run and commit.** Record BASE (`git rev-parse HEAD`) before the first commit. Acceptance
   green (the test you wrote, by name), the app started if wiring changed (a walking skeleton
   usually is wiring), commit the green thread with a clear message (on a branch in team mode,
   house lint clean; `delivery-doctrine:delivery-loop`).
4. **One critic pass, then own eyes.** Dispatch the critic once on the committed range (spec,
   quality, adversarial spec-gap); fix findings as new commits; then your own eye-pass. No
   iterate-to-cap loop. In team mode, open the PR; it merges on the user's go-ahead. Follow
   `delivery-doctrine:execution-hygiene` when running tests or any long command.

## What low gear drops (vs full gear)
- The wave plan and MVP/deferrals ceremony (`delivery-doctrine:thin-slice-planner` emits just the
  walking skeleton).
- The iterate-to-cap critic loop (one pass only).
- The accumulated acceptance suite and per-commit linting / static analysis (solo mode;
  in team mode the house CI/lint gates still apply).
- ADRs.

## What low gear never drops
- Test-first and a green, running result.
- One critic pass.
- Test structure and naming: given-when-then (`given…_when…_then…`) and zero comments.
  Low gear cuts process ceremony, not test quality.
- **Architecture fit.** Inside an existing codebase, honor its architecture — if the
  house style is hexagonal/DDD (enforced by convention or manually), conform to it via
  `delivery-doctrine:ddd-hexagonal-reviewer`. Skipping the hexagon is only for a greenfield throwaway with
  no house style to honor.

## Graduation
A low-gear task that turns out to matter is rebuilt in full gear, not promoted in place.
Toy code is disposable by definition.
