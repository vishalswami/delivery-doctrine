---
name: external-models
description: Use when a profile's `## Models` names a non-Claude model (`openrouter/`, `openai/` or
  `codex/`) for `second-reviewer`, `plan-reviewer` or `analysis`. How the second reviewer runs beside
  the critic, the plan reviewer beside the plan-critic, and how research splits into Claude
  retrieval and outside analysis, with `doctrine-external`; merging,
  failures, the ledger and how the user compares models.
allowed-tools: Bash(doctrine-external *)
---

# External models

Claude Code's Agent tool runs only Claude models, so a non-Claude model runs from Bash through
`doctrine-external`. The lead stays on Claude and keeps every tool (MCP servers, Notion, Slack,
databases); the outside model gets text, or, for `codex/`, a read-only sandbox working in one
folder (Codex's sandbox can read the whole machine; it is told to stay in that folder).

## Settings
In a profile's `## Models` (the personal profile usually; a repository profile wins):
- `second-reviewer: <id>[, <id>]`: reviews each critic-reviewed full-gear slice beside the critic.
- `plan-reviewer: <id>[, <id>]`: reviews the wave plan beside the plan-critic, before Gate 2.
- `analysis: <id>`: judges research questions from what a Claude retrieval subagent gathered.
- `analysis-mcp` and `plan-reviewer-mcp: <server> (<tool>, <tool>)[; <server> (...)]`: for a
  `codex/` analysis or plan-reviewer model,
  MCP servers from the user's `~/.codex/config.toml` it may use, each with the read-only tools
  it may call (names from `codex mcp get <server>`). A server without a list here or
  `enabled_tools` in config.toml is refused, and so is one disabled there. The list is the real
  limit, not the prompt: list read tools only. A server that does not load stops the run (exit 4):
  tell the user, who may need `codex mcp login <server>`. `ps` shows its url, command and args, not `env`.
- `off` turns any of them off. Unset, everything stays on Claude.

Ids name the provider: `openrouter/<vendor>/<model>` (key `OPENROUTER_API_KEY`, per token),
`openai/<model>` (key `OPENAI_API_KEY`, per token), `codex/<model>` (the user's Codex login and
plan quota; runs `codex exec` read-only in `--dir`, without the user's Codex config or the apps of
their ChatGPT account, no MCP servers but those the two settings above name, an allowlisted environment,
and only the core environment for its own shell commands). `codex/openrouter/<vendor>/<model>`
runs an OpenRouter model inside Codex the same way, so it can read the code and call MCP tools;
it bills `OPENROUTER_API_KEY` (the one key Codex then gets) and works in turns, so it spends
more tokens than the plain `openrouter/` id, which sees only the text it is sent. Codex is told
the smallest context window among the model's OpenRouter providers; a router id such as
`openrouter/auto` lists none, so it cannot run this way.
`openai/` uses chat completions; codex-family models go through `codex/`. Any id may end in
`@<effort>` (none, minimal, low, medium, high, xhigh) for the model's reasoning effort; `codex/`
defaults to medium, since the user's Codex config is skipped. The effort is forwarded as is; a
model without it may refuse the run (exit 4). A key comes from the environment, else the macOS
Keychain (service `delivery-doctrine`, account the variable's name) or the owner-only
`~/.config/delivery-doctrine/keys`; never a profile, another file or a message.

## Second reviewer
- Every full-gear slice the critic reviews (not low gear or inline mode), first pass only, one
  run per model, as a Bash call with `run_in_background: true` (a review takes minutes); read
  `--out` when done: `doctrine-external review <package> --model <id> --slice <slice file>
  --report <report> --profile <each language profile the critic would load> --dir <worktree>
  --out <scratch>/review-S<N>-<id with / as ->.md`
- It sees the package, slice file, report, test-first, ddd-hexagonal-reviewer and the profiles
  named; a `codex/` model may also read the worktree. It never re-reviews.
- The fix loop starts when both reviews are in, or the second has failed. One findings list,
  each finding tagged with its source (`critic`, `second: <id>`, `both`; the same defect from
  both is one finding at the higher rank). The implementer checks each against the code per
  `delivery-doctrine:review-feedback` and the lead rules on pushback, as for any finding. The
  critic is resumed for its re-review with the merged list.

## Plan reviewer
- Whenever the plan-critic runs, one run per model beside it, in the background like the second
  reviewer: `doctrine-external plan <spec folder> --model <id> --problem <the problem statement
  as given; when it came in chat, write it to <scratch>/problem.md first> --profile <the
  repository profile, when there is one> --dir <the base from slices.md: the repository root
  when it says in place, else that path under the root> --mcp <server>:<tool>,<tool> <one per
  plan-reviewer-mcp server, codex/ only> --out <scratch>/plan-review-<id with / as ->.md`
  (`<scratch>` from `build-scratch <spec folder>`).
- It sees the problem statement, plan.md, design.md, deferred.md, slices.md, the slice files,
  the planner's rules and the profiles given. A `codex/` model may also read the code at
  `--dir`; any other model sees no code, so the plan-critic alone checks the plan against it.
- The planner folds the findings in when both are in, or the plan reviewer has failed: one list,
  each finding tagged `plan-critic`, `second: <id>` or `both`. Each kept finding is checked
  against the problem statement before the plan changes; one that argues with the method (split
  by layer, design up front, fatter slices) is dropped and counted. A Set aside about the code
  is answered by the plan-critic's read on brownfield and dropped on greenfield. It runs once
  and never re-reviews.
- Gate 2 shows each model's ledger line.
- Gate 1 offers to skip it (grill-fast, grill-brownfield). On "plan-critic only", or any
  instruction like it, the planner does not run it for this feature and writes
  `plan review: <id> skipped by the user` as that model's ledger line.

## Research with an outside model
With a `codex/` analysis model and `analysis-mcp` set, there is no split: Codex reads the repo
and calls the listed tools itself, like a Claude research subagent.
`doctrine-external ask --model <id> --question "<question>" --dir <repo> --mcp <server>:<tool>,<tool>`
returns Conclusion, Evidence (with the tool calls behind each fact), Confidence and NEED.

Otherwise, when `analysis` names an outside model, a research question (more than about three
reads) splits in two:
1. **Retrieval, Claude** (fast tier for code; standard when it must pick what matters from
   documents, chat or query results). The lead briefs one retrieval subagent: the question,
   the sources to search (code paths, documents, chat, MCP servers, read-only queries) and the
   facts to bring back. It writes facts with their sources to `<scratch>/research-<topic>.md`, no
   conclusions; never credentials, tokens or keys.
2. **Analysis, the outside model.**
   `doctrine-external ask --model <id> --question "<question>" --context <that file> --dir <repo>`
   returns Conclusion, Evidence, Confidence and NEED.
3. A NEED that matters gets one more retrieval round, then ask again with both files
   (`--context` twice); at most two rounds.
   Before building on the conclusion, the lead checks two of its Evidence references.

## Failures
Exit 3 (no key or no codex) or a bad setting (an unknown model or `--mcp` server): one ledger
line, then Claude alone for the rest of the session. Exit 2 for a prompt over `--max-bytes`, 4
(API or codex error), 5 (timeout) or 6 (empty answer): one ledger line; that slice, plan or
question goes on with Claude. A plan review's line starts the ledger, in the scratch dir, before
the delivery loop does. An answer marked TRUNCATED is partial: use what it has and say so.

## Record and compare
Ledger, one line per run: `S3 second review: <id> <verdict>, <n> findings, <k> kept, <b> both,
<cost>`, `plan review: <id> <verdict>, <n> findings, <k> kept, <d> against the method, <cost>`
(a failed run: `plan review: <id> failed, exit <n>`) or `research <topic>: <id>, <confidence>,
<rounds> rounds, <k> of 2 references held, <cost>`; cost from the run's last line (all runs:
`~/.claude/doctrine-metrics/external.jsonl`). The wave gate's Observations give one line per model:
findings raised and kept, kept ones the critic missed, research answers that held, cost. That is
how the user compares models. The wave gate's PR list marks each PR `second review: <id>[, <id>]`
or `no second review`, showing which PRs no outside model has read.
