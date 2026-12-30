# Changelog

What changed for users in each release. Update with `claude plugin marketplace update
delivery-doctrine` then `claude plugin update delivery-doctrine`, and restart your sessions.

## 0.13.2

- The go-ahead for a merge is short: a line per PR, then only what is special to that merge, such as
  a step by hand, an order to release in, or something to check or watch. `doctrine-question`
  refuses one with nothing to choose that explains why merging matters or recommends it.
- A gate with nothing to choose needs no options and no recommendation, and an option that
  is only "change something" is refused on any point.
- Implementers report what a merge needs by hand or after it.

## 0.13.1

- `doctrine-external` runs Codex without the apps connected to your ChatGPT account (mail, chat,
  documents, code hosts), for every `codex/` model.
- An MCP server named with `--mcp` has to load: Codex waits for it, and the run stops with an error
  when it does not, instead of going on without its tools.
- The go-ahead at every gate is a point in the queue: requirements, wave plan and merge. The
  requirements are listed there, a bullet each, and the reply does not repeat them when the panel
  shows them.
- When your message names an open point, the lead is told to close or update it in that turn.
- A follow-up on a point is short: where it stands in one line, what you said, what is new, the
  options and a recommendation.
- With no point open, a short reminder still tells the lead where a question goes.
- After an update, a resumed session is told which of its loaded skills come from another version,
  so it loads them again.

## 0.13.0

- Every point that needs you has a number that it keeps through replies, research and follow-ups
  until it is settled. Numbers are never reused in a session. Answer by number:
  "1 yes 2 explain more".
- A question inside a wave is asked as soon as it comes up, while the other slices go on, and
  your answer resumes its slice at once. It no longer waits for the wave to go quiet.
- `doctrine-question` keeps the queue: `add`, `revise`, `close`, `clear`, `end`.
- Answering a settled number ("2 yes but ...") opens that point again under its number.
- The panel shows a point in full and the reply only ends with the open numbers, `Open: 7, 8`.
  Without the panel, or when you wrote from another device, a new point shows in full in the
  reply. "Show 7" brings one back.
- Every point has the same layout: who asks, what it is, why it matters, options as bullets and a
  recommendation, in short paragraphs. `doctrine-question` refuses any other.
- Research you ask for on a point comes back on that point, as a summary with the file that holds
  it.
- Questions no longer appear between the steps of a running turn, only in the panel and the reply.
- The panel's list is the live queue, with the next free number for a point of your own, and stays
  visible while your reply is being read. A point's number jumps to it. The lines above the prompt
  have an `open` button.
- The line above the prompt always names the next free number once numbering has started.
- The README's Ctrl+Q setup switches between prompt and panel over a half-typed message, and
  leaves nothing in the conversation.
- Grill questions and gate go-aheads use the same numbers; a grill's settled points are
  consolidated into the requirements before Gate 1.
- Close-out settles its feature's open points and clears the settled ones; the numbering goes on
  until you say the session is over for good.

## 0.12.0

- Open questions show in a panel beside the conversation in fullscreen rendering
  (`/tui fullscreen`), or as one line each above the prompt otherwise. Once you
  reply the questions are hidden, and only those still open return. Needs Claude Code 2.1.337 or
  later; older versions run the plugin without them.
- `/questions` opens the panel and moves the keyboard into it. README shows how to bind it to a key.
- `DOCTRINE_QUESTIONS=0` turns off the panel too.

## 0.11.6

- Open questions have a fixed shape, about ten lines: the decision in plain words, who raised it,
  what it is with an example, why it matters and how often, the options with their cost, the
  recommendation (`skills/delivery-loop/references/questions.md`).
- In the wave gate summary the open questions are its Decisions needed, not repeated below it.

## 0.11.5

- Open questions: a question asked while other work runs is kept in a file per session
  (`build-scratch --questions` prints its path) and ends every turn in full until you answer it,
  never as "still open" or "see above".
- New hook `open-questions.sh`: while that file holds questions, it hands them to the agent beside
  each message and subagent report. `DOCTRINE_QUESTIONS=0` turns it off.

## 0.11.4

- `doctrine-wait-run`: waits in the background on GitHub Actions runs named by run id, tag, branch
  or commit, and exits on the first failure, with the failed jobs, on a run held for approval, or once all
  have finished.
- The guard treats `doctrine-wait-run` like `doctrine-wait-pr`: main session, background only.

## 0.11.3

- Delivery loop: the wave gate summary goes out when the last slice reaches its PR, never
  waiting on CI, GREEN or review bots.

## 0.11.2

- `doctrine-wait-pr`: GREEN names the review decision (approved, review required, changes
  requested, or no required review) and the count of unresolved threads, e.g.
  `#12 GREEN (approved; 2 unresolved threads)`.
- `doctrine-wait-pr` no longer reports an unnamed CHECK_FAILED when GitHub's overall check state
  is FAILURE only because of a cancelled run beside another run of the same check; the PR is
  green once the rest pass.
- The PR lifecycle: the lead reports GREEN's review state as given and never guesses approval;
  the waiter merges nothing.

## 0.11.1

- Close-out rewrites the grill's acceptance behaviors in plan.md as rules of the live system,
  grouped by concept and unnumbered, and moves any decisions in plan.md to design.md.

## 0.11.0

- Context files: AGENTS.md is the default. A CLAUDE.md holding only `@AGENTS.md` is a shim and
  the content goes into AGENTS.md; a CLAUDE.md with content of its own stays the context file
  until the user agrees to move it into AGENTS.md; a package with content in both goes to the
  user. House rules or the repository profile can name another convention.
- Close-out gives each concept one source. A line elsewhere states the new fact in a clause
  and points to the doc that owns the concept, or to this spec's design.md. A design this build
  replaced keeps its text in the older spec or ADR under `Superseded by <path>`, and the older
  spec's Status line says so; a spec still in delivery is marked only on the user's yes.
- Close-out records a concept whose current design spans several live specs in the
  deferred.md of every spec involved, as its own grill and design task; the close-out PR does
  not merge specs.
- The close-out PR description opens with what needs the user, each item with a
  recommendation.

## 0.10.5

- Close-out no longer says who reviews the docs PR; the house rules decide.

## 0.10.4

- Close-out and the context-file format no longer set fixed line counts. They keep the spec
  docs and context files as short as their content allows, under the limits the house rules,
  the repository profile or a lint config set, and fall back to current best practice. A
  context file keeps one line per feature. The profile template's field is now "Size limits".

## 0.10.3

- Close-out fixes a stale line in a file another team owns the same way; its owners review
  the PR.

## 0.10.2

- Close-out corrects every concept whose facts the build changed, or showed a doc states
  wrongly, wherever the repository states it: other specs, READMEs, runbooks and every context
  file, not only those of the contexts the feature touched. Concepts include domain terms,
  owners, flows and limits, each searched by its code and prose names, old and new, and by the
  old fact's value. The PR description lists each concept, what changed and the files fixed.
  The injected doctrine says the same.

## 0.10.1

- `doctrine-wait-pr` no longer reports a cancelled run as CHECK_FAILED when the commit is green or
  another run of the same check finished or is still going (runs cancelled by workflow
  concurrency), and reports each failed check once.

## 0.10.0

- Critic: when spec compliance fails, stages 2 and 3 still run on the whole diff. Its Java
  profile list adds readable-java-style, gwt-testing and spring-boot.
- Delivery loop:
  - BASE is the branch slices.md names when the plan stacks on one; slices.md records it.
  - The dispatch gives the app's port, or says the lead starts the app after merge.
  - The lead pushes each fix after the first push; a thread is resolved once its fix is on
    the PR.
  - The wave gate's go-ahead covers the PRs shown; a resumed parked slice shows its own PR
    before it merges.
  - At the cap, a Critical is never deferred; before the cap the lead rules only on an
    implementer's evidence.
  - After the last wave, the whole acceptance suite runs once against the running app.
  - Commit modes moved to `references/commit-modes.md`.
- Every slice but a trivial one gets a critic; a slice stays one implementer, on the deep tier
  when it holds domain code.
- Low gear: one approval covers Gates 1 and 2 (the walking skeleton named at Gate 1); BASE is
  recorded before the first commit and the critic reviews the committed slice; a team-mode PR
  merges on the user's go-ahead, and the house lint applies in team mode. The second reviewer
  runs in full gear only.
- DOCTRINE and fast-path name grill-brownfield for existing code. grill-fast says where the
  Gate 1 documents go. The plan-critic gets the repository profile. The walking skeleton
  passes before any feature that builds on it.
- Tests: "run the tests that cover the change" everywhere; pytest marker runs take a target;
  test-first allows the `test_`/`Test` prefix a runner requires.
- `doctrine-wait-pr` reports a review that has not settled yet alongside whatever event ends
  the wait (GREEN, NO_CHECKS, another PR's event, TIMEOUT).
- `doctrine-external`: Codex error events come before its stderr warnings in error messages,
  and Codex runs with `approval_policy="never"`.

## 0.9.6

- Close-out lists each behavior the build changed (events, endpoints, tables, flags, states) and
  `git grep`s every doc outside the spec folder for it: other specs, READMEs, runbooks and
  context files that still describe the old behavior, by its old or new names, are fixed in the same PR (an ADR gets a
  pointer, not a rewrite). The verify reviewer checks that list too, and plan.md's Status line is
  checked against the release state again when the PR opens.

## 0.9.5

- Gate 2 opens with the plan-critic's verdict and each plan reviewer's line; a plan shown without
  them is not Gate 2. grill-brownfield's Gate 1 now carries the plan-review line itself, so a
  brownfield lead offers the skip without loading grill-fast.
- The plugin, marketplace and README descriptions mention the optional non-Claude reviewers.

## 0.9.4

- `codex/` runs report their tokens (in, cached, out) from Codex's event stream, and
  `codex/openrouter/` runs their cost at OpenRouter's list price. Every run that reaches the model, failed ones included, is appended to
  `~/.claude/doctrine-metrics/external.jsonl` with model, mode, exit, seconds, tokens and cost;
  `DOCTRINE_METRICS_DIR` moves it, `off` turns it off.

## 0.9.3

- The session-start injection is five hook commands (the doctrine in
  two parts, then the personal, team and local profiles), each under 9,000 bytes, below Claude Code's ~10 KB
  per-hook limit; a longer profile ends with where to read on.

## 0.9.2

- `doctrine-external` finds a key missing from the environment in the macOS Keychain (service
  `delivery-doctrine`, account the variable's name, e.g. `OPENROUTER_API_KEY`) or in
  `~/.config/delivery-doctrine/keys` (`NAME=value` lines; refused unless only the owner can read
  it). A session started from a terminal older than the key no longer skips the outside model.

## 0.9.1

- The Gate 1 summary ends with the plan review it will run (`Plan review: plan-critic + <id>`) when
  a `plan-reviewer` is set; "plan-critic only" skips the outside model for that feature.
- `codex/openrouter/` runs mask `OPENROUTER_API_KEY` in the answer, the `--out` file and error
  messages, since Codex holds the key in its environment.

## 0.9.0

- `codex/openrouter/<vendor>/<model>` runs an OpenRouter model inside Codex: it reads the code
  read-only and can call MCP tools, billed to `OPENROUTER_API_KEY`. Its context window comes from
  OpenRouter, so Codex does not compact early. Every `codex/` run's tail now gives the tokens
  it used.
- `plan-reviewer-mcp: <server> (<tool>, ...)` gives a `codex/` plan reviewer MCP tools, like
  `analysis-mcp`; `doctrine-external plan` takes `--mcp`.

## 0.8.0

- **Plan reviewer.** `plan-reviewer: <id>` in a profile's `## Models` has a non-Claude model review
  the wave plan next to the plan-critic before Gate 2, with the plan-critic's instructions and the
  planner's rules; it judges the plan inside the method, and findings that argue with it are
  dropped and counted. `doctrine-external plan <spec folder> --problem <file>` runs it; it needs
  the problem statement as the user gave it, the ground truth for its checks. A `codex/` model can read
  the code at the grill's base; others see the spec and plan only.

## 0.7.3

- With a `second-reviewer` set, the wave gate's PR list marks each PR
  `second review: <id>[, <id>]` or `no second review`, so the user can see which PRs no outside
  model has read.

## 0.7.2

- A model id may end in `@<effort>` (none, minimal, low, medium, high, xhigh), sent as the model's
  reasoning effort. `codex/` runs default to medium: they skip the user's Codex config, and without
  an effort Codex used none.

## 0.7.1

- `doctrine-external ask --mcp` refuses a server without a tool list (given as `server:tool,tool` or
  `enabled_tools` in the Codex config) and a server disabled there, so no MCP server opens all its tools.
- `codex` runs get an allowlisted environment (system basics, proxies, the variables the named MCP
  servers declare, and `DOCTRINE_CODEX_ENV`) instead of everything except `*_API_KEY`; Codex's own
  shell commands see only its core environment.

## 0.7.0

- **Non-Claude models, from Claude Code.** A profile's `## Models` can name `openrouter/<vendor>/<model>`,
  `openai/<model>` or `codex/<model>` (the user's Codex login) for two jobs; the new `external-models`
  skill holds the rules and `bin/doctrine-external` runs them. Keys stay in the environment.
  - `second-reviewer`: reviews each critic-reviewed slice beside the critic, with the critic's
    instructions. The lead merges both into one findings list tagged by source; the ledger and the
    wave gate record what each model found, kept and cost, so models can be compared.
  - `analysis`: with a non-Claude model, research splits: a Claude subagent gathers facts with every
    tool it has (code, MCP servers, documents, read-only queries) and the chosen model judges them.
    With Claude (the default) nothing changes. A `codex/` analyst can instead research itself through
    the MCP servers and tools `analysis-mcp` names from the user's Codex config.
  - Codex runs read-only, without the user's Codex config (no MCP servers unless named) and with API
    keys removed from its environment.
- `doctrine-wait-pr` no longer sleeps past `--max` while the GitHub quota is low.

## 0.6.4

- **The brownfield grill reads the latest base.** It fetches, names the base and its sha in its
  first message, and reads in place only when the checkout is clean at that commit; otherwise
  it reads a detached worktree of the base in the build's scratch dir. Research subagents, the
  planner and the plan-critic read the same path; slices.md records it (relative to the repo
  root) with the sha, and the first wave removes it and says what moved since.
- **The wave gate goes out before CI finishes.** The summary is sent as soon as the last slice
  reaches its PR, so the user reviews while CI and review bots run. Later events come as short
  follow-ups naming the PR; a fix that changes behavior, or a bot finding the lead would not
  simply fix, waits for the user before merging.
- **Close-out keeps facts, not history.** plan.md holds the status and the requirements as
  current behavior: no slice numbers, PR links, planned-versus-built notes, run logs or check
  lists. A departure becomes the current fact in design.md, or nothing. The verify reviewer
  checks that no history was kept.
- delivery-loop is back within the 120-line limit: the PR lifecycle (waiter events, merging,
  cleanup), worktree setup and inline mode moved to `skills/delivery-loop/references/`, read
  when the loop reaches them.

## 0.6.3

- `doctrine-wait-pr` checks every 30 s instead of 60 s, so an event reaches the session up to
  30 s sooner. Each check costs one point of GitHub's hourly GraphQL quota; when fewer than 500
  points are left, it slows to a quarter of its pace.

## 0.6.2

- **doctrine-wait-pr.** Waits on one or more pull requests in the background and exits on the
  first event: a failed check, conflict, merge, close, removal from the merge queue, new review
  activity (once quiet), auto-merge turned off, all green, or no checks. `--skip-green` lets a
  restart wait past PRs already green. The shell polls `gh`; the session spends no tokens until
  something happens. The delivery loop runs it after each push and at the wave gate.
- The guard treats `doctrine-wait-pr`, `gh run watch` and `gh pr checks --watch` like sleep-poll
  loops: main-session background only.

## 0.6.1

- **Models on every dispatch.** The doctrine and the long-session reminder now say every
  Agent call sets `model` from its task kind, research and checks included, not only
  building. The fallback sentence is corrected: a built-in agent without `model` runs on the
  main session's model.
- **Research goes to a subagent.** A question needing more than about three reads goes to
  one subagent of its task kind, which returns the conclusion with file:line references.
  grill-brownfield says the same.
- **Questions wait until nothing runs.** Inside a wave, a slice that needs the user's answer
  is parked; the lead asks all held questions at once when no subagent is out. The wave gate
  summary lists Observations and Decisions needed, each readable alone.
- **Test scope stays with the implementer.** A brief repeats the test rule and never widens
  it to whole suites.
- **Background waits.** The guard allows a sleep-poll loop in the main session's background
  commands, for remote work such as CI that sends no completion notice. A foreground loop,
  or any loop in a subagent, is still denied.

## 0.6.0

- **Skill check.** Before acting on each message, the agent writes a one-line YES/NO for the
  skills that could apply and loads every YES. Candidates follow the repository's language.
  `DOCTRINE_SKILL_CHECK=0` turns it off.
- **Guard switches.** `DOCTRINE_GUARD=0` turns the guard off; `DOCTRINE_GUARD_HYGIENE=0` keeps
  only the destructive-command blocks and drops the wide-test and sleep-poll blocks.
- **diagnose** skill and `doctrine-diagnose` command: explains why a session did not follow the
  doctrine (skills never loaded, guard denials, missing language profile) and writes a scrubbed
  bundle for a bug report.
- The guard has a regression suite (`tests/guard.py`), run in CI on Linux and macOS.
- README: uninstalling, contribution policy.

## 0.5.3 to 0.5.8

- Guard hardening after adversarial review. It matches the raw command, so quoting a word,
  splitting flags (`-r -f`), putting `git -C dir` first or continuing a line with a backslash
  no longer slips a destructive command past it. A commit message that only mentions such a
  command is refused too; write it to a file and use `git commit -F <file>`.
- `plugin.json` gains homepage and repository; third-party notices completed.

## 0.5.2

- Java skills trimmed to their checklists, depth moved to `references/`.
- Language baselines pinned to the oldest fully supported releases: Java 25 with Spring Boot 4.1,
  Go 1.26, Python 3.14.
- Examples made neutral (orders, customers, bookings).

## 0.5.1

- README rewritten, with a flow diagram. Commit messages say what changed.

## 0.5.0

- Language profiles: new `java-domain` skill; domain types and layout for Go and Python, with
  adapter, concurrency and security references. Profiles load in the main session too, not
  only in subagents.

## 0.4.0

- Stands on its own: the parts of superpowers it relied on are adapted in, with credit. New
  skills `delivery-loop`, `test-first`, `systematic-debugging`, `review-feedback`; commands
  `build-scratch` and `review-package`.
- Long-session anchor: past 150k tokens of context, restates the core rules next to each message.
- Eval suite, run with `claude plugin eval . --scaffold`.

## 0.3.1

- Context files (CLAUDE.md or AGENTS.md) per part of the codebase, kept current at close-out.
- Model tiers (deep, standard, fast) with per-task and per-agent overrides in a personal profile.

## 0.3.0

- Repository profiles that are symlinks are ignored; profiles are capped in size.

## 0.2.0

- Waves of parallel slices, close-out after launch, repository profiles.

## 0.1.x

- First releases: the doctrine, skills, implementer and critic agents, the guard and session
  hooks; local test runs scoped to what changed; keep-awake on macOS.
