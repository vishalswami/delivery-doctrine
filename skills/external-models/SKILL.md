---
name: external-models
description: Use when a profile's `## Models` names a non-Claude model (`openrouter/`, `openai/` or
  `codex/`) for `second-reviewer` or `analysis`. How the second reviewer runs beside the critic and
  how research splits into Claude retrieval and outside analysis, with `doctrine-external`; merging,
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
- `second-reviewer: <id>[, <id>]`: reviews each critic-reviewed slice beside the critic.
- `analysis: <id>`: judges research questions from what a Claude retrieval subagent gathered.
- `analysis-mcp: <server> (<tool>, <tool>)[; <server> (...)]`: for a `codex/` analysis model,
  MCP servers from the user's `~/.codex/config.toml` it may use, each with the read-only tools
  it may call (names from `codex mcp get <server>`). A server without a list here or
  `enabled_tools` in config.toml is refused, and so is one disabled there. The prompt tells
  Codex to look up only, but the list is the real limit: list read tools only. Its url,
  command and args are visible to `ps` on this machine; its `env` values are not.
- `off` turns any of them off. Unset, everything stays on Claude.

Ids name the provider: `openrouter/<vendor>/<model>` (key `OPENROUTER_API_KEY`, per token),
`openai/<model>` (key `OPENAI_API_KEY`, per token), `codex/<model>` (the user's Codex login and
plan quota; runs `codex exec` read-only in `--dir`, without the user's Codex config, so no
MCP servers unless `analysis-mcp` names them, an allowlisted environment, and only the core
environment for its own shell commands).
`openai/` uses chat completions; codex-family models go through `codex/`. Any id may end in
`@<effort>` (none, minimal, low, medium, high, xhigh) for the model's reasoning effort; `codex/`
defaults to medium, since the user's Codex config is skipped. The effort is forwarded as is; a
model without it may refuse the run (exit 4). Keys live in the user's
environment, never in a profile, a file or a message.

## Second reviewer
- Every slice the critic reviews, first pass only, beside the critic, one run per model, as a
  Bash call with `run_in_background: true` (a review takes minutes); read `--out` when done:
  `doctrine-external review <package> --model <id> --slice <slice file> --report <report>
  --profile <each language profile the critic would load> --dir <worktree>
  --out <scratch>/review-S<N>-<id with / as ->.md`
- It sees the package, slice file, report, test-first, ddd-hexagonal-reviewer and the profiles
  named; a `codex/` model may also read the worktree. It never re-reviews.
- The fix loop starts when both reviews are in, or the second has failed. One findings list,
  each finding tagged with its source (`critic`, `second: <id>`, `both`; the same defect from
  both is one finding at the higher rank). The implementer checks each against the code per
  `delivery-doctrine:review-feedback` and the lead rules on pushback, as for any finding. The
  critic is resumed for its re-review with the merged list.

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
Exit 3 (no key or no codex) or a bad setting (an unknown model or `--mcp` server): one ledger line, then Claude alone for the rest
of the session. Exit 2 for a prompt over `--max-bytes`, 4 (API or codex error), 5 (timeout) or
6 (empty answer): one ledger line; that slice or question goes on with Claude. An answer marked
TRUNCATED is partial: use what it has and say so.

## Record and compare
Ledger, one line per run: `S3 second review: <id> <verdict>, <n> findings, <k> kept, <b> both,
<cost>` or `research <topic>: <id>, <confidence>, <rounds> rounds, <k> of 2 references held, <cost>`.
The wave gate's Observations give one line per model: findings raised and kept, kept ones the
critic missed, research answers that held, cost. That is how the user compares models and tunes
the settings. The wave gate's PR list marks each PR `second review: <id>[, <id>]` or
`no second review`, so the user can see which PRs no outside model has read.
