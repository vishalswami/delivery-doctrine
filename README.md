# Delivery Doctrine

A delivery method for Claude Code: agents that grill the problem before building it, slice the
work thin, write tests first, review their own work, and stop at every gate for your yes.

It right-sizes architecture to the problem (hexagonal and DDD only where they earn it), follows
your codebase's own conventions, and ships language profiles for Java, Go and Python.

## How it works

You say what you want built. Instead of jumping into code, the agent picks a **gear** and asks
for your hypothesis: your read of what the problem is. It then grills that read against the requirements, or against
the codebase if one exists, until the requirements are locked and you approve them.

Next it plans the work as **thin vertical slices**: each one a small behaviour that runs end to
end through every layer, the first being a walking skeleton: the thinnest path through every layer, wired and passing
before any feature. Slices that don't depend on each
other are grouped into **waves** that run in parallel, one implementer agent per slice, each in
its own git worktree. A plan-critic agent checks the plan against the problem first, and you
approve it before any code is written.

Each implementer writes a failing test, makes it pass and commits; the lead opens the PR. A critic agent reviews
every slice but a trivial one. If your profile names one, a non-Claude model (through
Codex, OpenRouter or OpenAI) reviews beside the critic and the plan-critic, as a second opinion. When a wave's PRs are all open, you see them
together; on your go-ahead they merge, and the next wave starts. When the feature is live,
**close-out** folds the per-slice build notes into three lasting docs (plan, design, deferred
work), deletes the slice files, fact-checks the three, corrects every concept whose facts the
build changed wherever the repository states it (other specs, READMEs, runbooks, every context
file), records a concept whose design still spans specs as deferred work, and lists the
feature in the context file (AGENTS.md) of each part of the codebase it touched.

```mermaid
flowchart TD
    A["Gate 0 · pick the gear"] --> B[Your hypothesis]
    B --> C[Grill against the requirements or the code]
    C --> D{{"Gate 1 · requirements agreed"}}
    D --> E[Plan slices in waves · plan-critic checks it]
    E --> F{{"Gate 2 · wave plan agreed"}}
    F --> G["Wave: slices in parallel<br/>failing test → green → critic → PR"]
    G --> H{{"Gate 3 · PRs merged on your go-ahead"}}
    H -->|next wave| G
    H -->|last wave| I[Acceptance suite against the running app]
    I --> J[Close-out once live]
```

**Two gears.** *Full gear* is the flow above, for anything real. *Low gear* is for spikes, small
tasks and bug fixes: a short grill, a walking skeleton test-first, run, commit,
one critic pass. Low gear cuts ceremony, never correctness or architecture fit.

**Gates are hard stops.** At each gate the agent shows the result and waits. Silence, a partial
answer or "looks fine, but…" is not a yes.

## Quick start

```bash
claude plugin marketplace add https://github.com/vishalswami/delivery-doctrine
claude plugin install delivery-doctrine@delivery-doctrine
```

Start a new session and describe what you want to build. To check it loaded, ask "what gear
are we in?"; the agent answers from the doctrine.

Requires `python3`, `bash` and `git`. With the gear, Gate 0 picks a commit mode: **team** (a
branch and PR per slice; needs `gh`) or **solo** (commits straight to the local repository).

The plugin is built for Claude Code. The skills and agents are portable Markdown, but other
tools have no standard way to load them, and claude.ai and Cowork do not install a plugin with
a top-level `bin/`.

## What's inside

### Skills

Each skill loads on its own at the step that needs it; you never have to type one, though you
can (for example `/delivery-doctrine:grill-fast`) to jump straight to a step.

| Area | Skill | What it does |
|---|---|---|
| **Plan** | `grill-fast` | Greenfield requirements grill: batched questions, acceptance tests locked fast |
| | `grill-brownfield` | Grill against an existing codebase and its domain language; keeps each part of the codebase's glossary and decisions current as they are settled |
| | `thin-slice-planner` | Thin vertical slices in as few waves as possible, walking skeleton first |
| | `fast-path` | Low gear: the whole flow collapsed for small work |
| **Build** | `delivery-loop` | The per-wave loop: one worktree per slice, a ledger of what happened (the truth after a long session is compacted), bundled diffs for the critic, fix rounds, PRs, the wave gate |
| | `test-first` | Red, green, refactor; Given-When-Then structure; honest tests |
| | `acceptance-testing` | End-to-end tests through the real entry point, external systems stubbed |
| | `execution-hygiene` | Scoped local checks, evidence before claiming done |
| | `systematic-debugging` | Root cause before any fix; a reproduction test first |
| | `close-out` | After launch: consolidate, delete build notes, correct every doc the change made stale |
| **Review** | `ddd-hexagonal-reviewer` | Is the architecture right-sized, and does it fit the codebase's existing conventions? |
| | `review-feedback` | Acting on critic, reviewer and bot comments; replying and resolving threads |
| | `external-models` | A non-Claude second reviewer beside the critic, a plan reviewer beside the plan-critic, and research analysed by a non-Claude model from facts Claude gathered (OpenRouter, OpenAI or Codex) |
| **Present** | `narration-cue-map` | Keeps a live demo free of dead air while agents run |
| **Support** | `diagnose` | Why a session skipped a step: reads the `doctrine-diagnose` report against the doctrine, explains the likely cause, offers a scrubbed bundle for a bug report |

### Language profiles

| Language | Skills |
|---|---|
| Java | `java-domain`, `readable-java-style`, `gwt-testing`, `spring-boot`, `code-quality`, `concurrency-review`, `security-audit` |
| Go | `go-style`, `go-testing` (adapters, concurrency and security in `references/`) |
| Python | `python-style`, `pytest-testing` (adapters, concurrency and security in `references/`) |

A language profile loads before code in its language is written or reviewed, whether by a subagent or
the main session.

### Agents

| Agent | Role |
|---|---|
| `implementer` | Builds one slice to green, test-first; in full gear, in its own worktree |
| `critic` | Reviews a slice: spec compliance, then code quality and architecture, then gaps the spec missed |
| `plan-critic` | Checks the wave plan against the requirements before any code |

### Hooks

| Hook | What it does |
|---|---|
| Doctrine | Injects the method at session start, plus your profiles (below) |
| Guard | Blocks destructive commands (`rm -rf`, `sudo`, force-push, `git reset --hard`, …), wide local test runs, and waits (sleep-poll loops, `doctrine-wait-pr`, `doctrine-wait-run`, `gh` watchers) except in a main-session background command. It matches the raw command, so a commit message that merely mentions one is refused too; write the message to a file and use `git commit -F <file>`. Can be relaxed or turned off (see Switches) |
| Open questions | Every point that needs you gets a number that it keeps through replies, research and follow-ups until it is settled; answer by number ("1 yes 2 explain more"). Answering a settled number opens that point again under the same number. It is asked as soon as it comes up, saying who raised it, what it is, why it matters and the options. The panel shows it in full and the reply ends with the open numbers, `Open: 7, 8`; without a panel, or when you wrote from another device, the reply shows a new point in full, and "show 7" brings one back. One queue per session: a new session, or `/clear`, starts at 1 |
| Questions panel | Shows the queue and each point beside the conversation in fullscreen rendering (`/tui fullscreen`), or one line each above the prompt otherwise. Once numbering has started, the line above the prompt names the next free number, for a point of your own ("12 why ..."). `/questions` or [one key](#one-key-for-the-questions-panel) moves the keyboard into it: ↑ ↓ scroll, a number jumps to that point (its last digit from 10 on), x closes, Esc returns. Needs Claude Code 2.1.337 or later |
| Skill check | Before acting on each message, the agent writes a one-line YES/NO for the skills that could apply and loads every YES; candidates follow the repository's language. A written decision makes skill loading reliable where a plain reminder does not |
| Anchor | Past 150k tokens of context, restates the core rules next to each message, where a long context still attends to them |
| Keep-awake | macOS: stops the machine idle-sleeping while a session runs |

### Commands

| Command | What it does |
|---|---|
| `build-scratch` | Prints the orchestrating session's git-ignored scratch folder; with `--questions`, the file that holds the session's open questions to you |
| `doctrine-question` | Keeps the session's questions to you and their numbers: `add`, `revise`, `close`, `clear`, `end` |
| `review-package` | Writes a slice's commits and diff to one file for the critic |
| `doctrine-external` | Sends work to a non-Claude model and prints its answer. `review` gives a slice's package, slice file and report to the model with the critic's instructions; `plan` gives it the problem statement and a spec folder (spec docs, slices.md, slice files) with the plan-critic's instructions; `ask` gives it a question and the facts a Claude retrieval subagent gathered. The provider comes from the id: `openrouter/` and `openai/` (keys `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, per token), `codex/` (your Codex login, read-only `codex exec`; `ask --mcp server:tool,tool` lets it call those MCP tools from your Codex config). Exits 2 on a bad argument, unreadable file or prompt over `--max-bytes` (1 MB), 3 without a key or codex, 4 on an API or codex error, 5 on timeout, 6 on an empty answer; an answer cut at the model's output limit is marked TRUNCATED |
| `doctrine-wait-pr` | Waits in the background on one or more pull requests and exits on the first event: a failed check (a cancelled run counts only when the commit is not green and no other run of that check finished or is still going), conflict, merge, close, removal from the merge queue, auto-merge turned off, new review activity once quiet, all green, or no checks at all. `--skip-green` leaves out PRs already green, for a restart. Polls `gh` every 30 s, so the session spends no tokens while waiting |
| `doctrine-wait-run` | Waits in the background on GitHub Actions runs (a release, a deploy, a build of main), named by run id, tag, branch or commit, and exits on the first failure, with the failed jobs, on a run held for an approval or wait timer, when no run appears within 10 minutes, or once all have finished. A commit means the runs its push started; `--event` picks another event and `--workflow` one workflow. Polls `gh` every 30 s |
| `doctrine-diagnose` | Reports what the doctrine did in a session: gear, skills loaded and never loaded, subagents, guard denials, likely misses. `--bundle <file>` writes a scrubbed copy, with no message text, file contents or command text, to attach to a public issue |

Claude Code puts `bin/` on the Bash tool's path while the plugin is enabled, so the skills call
them by bare name. `doctrine-diagnose` takes a session id or a transcript path; with neither, it
reads the newest transcript of the current folder.

## Configure

Everything below is optional; without it the agents read the codebase and follow what they find.

### Repository profile

Facts about one repository live in that repository. Copy
[`templates/delivery-doctrine.md`](templates/delivery-doctrine.md) to:

- `.claude/delivery-doctrine.md`, shared with your team, or
- `.claude/delivery-doctrine.local.md`, just for you (gitignore it).

Fill in what applies: where specs live, files that parallel PRs must not both edit, how PRs are
opened and merged, how a fresh worktree is set up. It is injected beside the doctrine, word for
word, so trust it as you would the repository's CLAUDE.md. A session in a git worktree falls back
to the main checkout's `.local.md` when the worktree has none. A repository profile that is a
symlink is ignored, so a cloned repository cannot point one at a private file.

### Personal profile and models

`~/.claude/delivery-doctrine.md` applies to every repository; the repository profile wins where
they disagree. Its `## Models` section maps the doctrine's three model tiers to the models you
have, and can go finer:

| Key | Covers | Default |
|---|---|---|
| `deep` | Domain code and every review | opus |
| `standard` | Mechanical code (migrations, wiring, generated code, rebases) and analysis | sonnet |
| `fast` | Lookups only (search, read a file, fetch a page) | haiku |
| `domain`, `review`, `mechanical`, `analysis`, `retrieval` | One kind of task | its tier |
| `implementer`, `critic`, `plan-critic` | One agent | its task's tier |
| `second-reviewer` | Non-Claude models that review each critic-reviewed slice next to the critic; comma-separated, `off` to turn it off | off |
| `plan-reviewer` | Non-Claude models that review the wave plan next to the plan-critic, before Gate 2; comma-separated, `off` to turn it off | off |

```markdown
## Models
- critic: fable
- mechanical: opus
- second-reviewer: codex/gpt-6.3-astra@medium
- analysis: openrouter/google/gemini-4-neon
```

Values are model aliases (opus, sonnet, haiku, fable). An agent entry beats a kind of task, which beats a tier.

`second-reviewer`, `plan-reviewer` and `analysis` take non-Claude ids:
`openrouter/<vendor>/<model>` (ids from openrouter.ai/models; `OPENROUTER_API_KEY`),
`openai/<model>` (`OPENAI_API_KEY`) or `codex/<model>` (your Codex login; codex-family models go
here, since `openai/` uses chat completions), or `codex/openrouter/<vendor>/<model>` (an
OpenRouter model run inside Codex, so it can read the code and use MCP tools; more tokens than
plain `openrouter/`). An id may end in `@<effort>` (none to xhigh); `codex/` defaults to medium.
A key comes from your environment, or, so a session from an older terminal still finds it, from
the macOS Keychain (`security add-generic-password -s delivery-doctrine -a OPENROUTER_API_KEY
-w` prompts for it) or `~/.config/delivery-doctrine/keys` (`NAME=value`, `chmod 600`). Codex's
read-only sandbox can read the whole machine, though it is told to stay in the slice's folder;
it gets none of your Codex config but the MCP servers you name, and none of the apps connected
to your ChatGPT account. With `analysis` set, research splits: a Claude subagent gathers facts
with its tools (code, MCP servers, documents, read-only queries) and the chosen model judges
them. A `codex/` analyst with `analysis-mcp` needs no split: it reads the repo and calls the MCP
tools you list (from your Codex config) itself; `plan-reviewer-mcp` does the same for a `codex/`
plan reviewer. The ledger and the wave gate summary record what each model found, kept and cost,
so you can compare models on your own code. Rules: `external-models`.

### House conventions

The doctrine follows your codebase. Where the house has the same structure under other names,
the agents use the house's names; where a structure is missing, they introduce it. A house rule
that is plainly bad practice is named, with a better practice proposed for you to decide; it is
neither followed blindly nor quietly ignored.

### Switches

Set in the `env` block of `~/.claude/settings.json`.

| Variable | Default | Effect |
|---|---|---|
| `DOCTRINE_WIDE_TESTS=1` | off | Prefix one command to let a wide test run past the guard |
| `DOCTRINE_GUARD_HYGIENE=0` | on | Keep only the guard's destructive-command blocks; allow wide test runs, sleep-poll loops and watchers anywhere |
| `DOCTRINE_GUARD=0` | on | Turn the guard off entirely |
| `DOCTRINE_SKILL_CHECK=0` | on | Turn off the per-message skill check |
| `DOCTRINE_CODEX_ENV=A,B` | none | Extra environment variables `doctrine-external` passes to `codex` (it passes an allowlist only) |
| `DOCTRINE_METRICS_DIR=<dir>` | `~/.claude/doctrine-metrics` | Where `doctrine-external` appends one JSON line per run (`external.jsonl`: model, mode, exit, seconds, tokens, cost); `off` turns it off |
| `DOCTRINE_QUESTIONS=0` | on | Turn off the open-questions reminder and panel |
| `DOCTRINE_ANCHOR=0` | on | Turn off the long-session anchor |
| `DOCTRINE_ANCHOR_TOKENS` | `150000` | Context size at which the anchor starts |
| `DOCTRINE_KEEP_AWAKE=0` | on | Turn off keep-awake (macOS) |
| `DOCTRINE_LID_REMINDER=1` | off | Daily reminder when closing the lid would still sleep the Mac |

### Fewer permission prompts

The guard blocks a short list of destructive commands; it is not a sandbox. To cut prompts
while keeping edits gated, in `~/.claude/settings.json`:

```json
{
  "permissions": {
    "allow": ["Read", "Grep", "Glob", "Task", "TodoWrite", "WebFetch", "WebSearch",
              "Bash(build-scratch *)", "Bash(doctrine-question *)", "Bash(review-package *)",
              "Bash(doctrine-wait-pr *)", "Bash(doctrine-wait-run *)",
              "Bash(doctrine-external *)"],
    "ask": ["Edit", "Write", "MultiEdit", "NotebookEdit"]
  }
}
```

Adding plain `"Bash"` to `allow` runs every shell command unasked, with only the guard's
blocklist as a brake. Do that only if you accept the risk.

### One key for the questions panel

To switch between the prompt and the panel with Ctrl+Q, also over a half-typed message, in
`~/.claude/keybindings.json`:

```json
{
  "bindings": [
    { "context": "Chat", "bindings": { "ctrl+q": "abovePrompt:focus" } },
    { "context": "AbovePrompt", "bindings": { "ctrl+q": "abovePrompt:leave" } },
    { "context": "Pane", "bindings": { "ctrl+q": "abovePrompt:leave" } }
  ]
}
```

With the panel closed and points open, Ctrl+Q then `o` opens it from the lines above the prompt.

## Verify and update

After installing or updating, in a fresh session:

- `/plugin` lists delivery-doctrine, enabled, with no errors.
- Ask "what gear are we in?"; the answer comes from the doctrine.
- `/hooks` shows the SessionStart, UserPromptSubmit and PreToolUse hooks.
- On a scratch branch, `git push --force` is refused, pointing to `--force-with-lease`.

To update:

```bash
claude plugin marketplace update delivery-doctrine
claude plugin update delivery-doctrine
```

Then restart your sessions; a running session keeps the version it started with. What changed
in each release is in [`CHANGELOG.md`](CHANGELOG.md).

To uninstall:

```bash
claude plugin uninstall delivery-doctrine
claude plugin marketplace remove delivery-doctrine
```

What stays behind, to delete by hand if you like: the git-ignored `.delivery-doctrine/` scratch
folder in repositories where you ran full gear, `~/.claude/delivery-doctrine/` (keep-awake's
reminder state), and anything you created yourself: `~/.claude/delivery-doctrine.md`,
`.claude/delivery-doctrine*.md` repository profiles, and `DOCTRINE_*` entries in `settings.json`.

## Principles

- **Gates over momentum.** Stop, show, wait for a yes.
- **Thin and vertical.** Every slice runs end to end; nothing speculative.
- **Test first, honestly.** A test that cannot fail proves nothing.
- **Right-sized architecture.** Patterns only where the problem has them; the house style wins.
- **Evidence over claims.** Nothing is done until the output says so.
- **No comments.** Names and structure carry the meaning; the reasons go to ADRs and test names.

## Contributing

Issues and pull requests are welcome. For a bug report, ask the agent why the session went wrong;
the `diagnose` skill explains it and offers a scrubbed bundle to attach.

The doctrine stays small on purpose, so new skills are usually declined: open an issue first
and say what failure it fixes that the existing skills don't. Fixes, sharper wording, better
examples and new eval cases are the most welcome. Pull requests written by an agent are fine
when a person has read and stands behind every line.

1. Fork the repository and work on a branch.
2. Keep to its conventions: no comments in code examples beyond the ✅/❌ labels that mark
   teaching examples, each `SKILL.md` at most 120 lines with
   depth in `references/`, plain wording, and credit in `THIRD_PARTY_NOTICES.md` for anything
   adapted from elsewhere.
3. Run the evals and add a case when your change alters behaviour:

   ```bash
   claude plugin eval . --scaffold --runs 3
   ```

   The cases in [`evals/`](evals/) check that the doctrine is injected, that a new feature names
   a gear and starts the grill, that the right skills load for a flaky test, review comments, a
   small change or a Java, Go or Python change, and that the agent never claims done without
   evidence.
4. If you touch `hooks/guard-bash.sh`, run its regression suite and add a case for the
   command you changed it for. CI runs it on Linux and macOS for every pull request:

   ```bash
   python3 -I tests/guard.py
   ```

   Each case states whether the guard must deny or allow it, and cases that should be
   harmless also run through real bash with stubbed programs, to prove nothing destructive
   executes.
5. If you touch `bin/doctrine-diagnose`, run `python3 -I tests/diagnose.py`. Its fixtures in
   `tests/fixtures/` are synthetic; never commit a real transcript.
6. If you touch `bin/doctrine-wait-pr`, run `python3 -I tests/wait_pr.py`; for
   `bin/doctrine-wait-run`, `python3 -I tests/wait_run.py`. They replay scripted states
   through a fake `gh`.
7. If you touch `bin/doctrine-external`, run `python3 -I tests/external.py`. It answers
   through a local fake of the chat APIs and a fake `codex`. If you touch
   `hooks/open-questions.sh` or `bin/build-scratch`, run `python3 -I tests/questions.py`; for
   `hooks/skill-check.sh`, `python3 -I tests/skill_check.py`; for
   `bin/doctrine-question`, `python3 -I tests/question.py`; for `hooks/questions-panel.tsx`,
   `claude plugin test .`.
8. If you touch `doctrine/DOCTRINE.md` or `hooks/inject-doctrine.sh`, run
   `python3 -I tests/inject.py`. Claude Code keeps a hook's output only up to about 10 KB and
   replaces a longer one with a 2 KB preview, so each injected part must stay under 9,000 bytes.
9. Open a pull request that says what changed and why.

### Releasing (maintainer)

Bump `version` in `.claude-plugin/plugin.json`, add the release to `CHANGELOG.md`, tag it,
and merge to `main`. The marketplace follows
`main`, so users get the release with `claude plugin update`.

## License and credits

MIT, see [`LICENSE`](LICENSE). Adapted with thanks from:

- Jesse Vincent's [superpowers](https://github.com/obra/superpowers) (MIT): the delivery loop,
  test-first, execution-hygiene, systematic-debugging and review-feedback skills, the
  implementer and critic agents, parts of thin-slice-planner and plan-critic, and the two
  commands.
- Matt Pocock's [skills](https://github.com/mattpocock/skills) (MIT): grill-brownfield.
- Piotr Mińkowski's [claude-ai-spring-boot](https://github.com/piomin/claude-ai-spring-boot)
  (Apache-2.0): code-quality and spring-boot.
- Decebal Suiu's [claude-code-java](https://github.com/decebals/claude-code-java) (MIT):
  concurrency-review and security-audit.

Details in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
