#!/bin/bash
# SessionStart: inject the doctrine and the profiles, one part per hook command.
#   inject-doctrine.sh doctrine 1|2   the doctrine, split at the section heading nearest its middle
#   inject-doctrine.sh personal       ~/.claude/delivery-doctrine.md (every repository)
#   inject-doctrine.sh repo           .claude/delivery-doctrine.md (the team's, committed)
#   inject-doctrine.sh local          .claude/delivery-doctrine.local.md (personal, gitignored); a
#                                     worktree has no copy, so it falls back to the main checkout's
# Claude Code keeps a hook's output in context only up to about 10 KB; past that it shows a
# 2 KB preview and a file path, and the rest is lost. So each part stays under LIMIT bytes, and
# a longer profile ends with where to read on. Hooks may run in any order, so each part says
# where it stands. Symlinked repository profiles are skipped (a cloned repo could point one at a
# private file); the personal one is the user's own and may be a symlink.
LIMIT=${DOCTRINE_HOOK_LIMIT:-9000}
part=${1:-doctrine}
export HOOK_INPUT="$(cat)"

show() {
    python3 -I - "$1" "$2" "$LIMIT" <<'PY'
import sys
path, title, limit = sys.argv[1], sys.argv[2], int(sys.argv[3])
text = open(path, encoding="utf-8", errors="replace").read()
head = f"\n## {title}\n\n"
if len((head + text).encode()) <= limit:
    print(head + text, end="")
    sys.exit(0)
lines, kept, size = text.split("\n"), [], len(head.encode()) + 200 + len(path.encode())
lines = [l + "\n" for l in lines[:-1]] + ([lines[-1]] if lines[-1] else [])
for line in lines:
    if size + len(line.encode()) > limit:
        break
    kept.append(line)
    size += len(line.encode())
print(head + "".join(kept), end="")
print(f"\n[This profile continues: Read {path} from line {len(kept) + 1} before acting on it.]")
PY
}

case "$part" in
doctrine)
    python3 -I - "${CLAUDE_PLUGIN_ROOT}/doctrine/DOCTRINE.md" "${2:-1}" <<'PY'
import re, sys
text = open(sys.argv[1], encoding="utf-8").read()
heads = [m.start() for m in re.finditer(r"^## ", text, re.M)]
half = len(text.encode()) / 2
cut = min(heads, key=lambda i: abs(len(text[:i].encode()) - half)) if heads else len(text)
if sys.argv[2] == "1":
    print(text[:cut] + "\n[The doctrine continues in part 2 of 2, injected beside this one.]", end="")
else:
    print("# Delivery Doctrine, part 2 of 2 (continued)\n\n" + text[cut:], end="")
PY
    exit 0 ;;
personal)
    f="$HOME/.claude/delivery-doctrine.md"
    [ -f "$f" ] && show "$f" "Personal profile (~/.claude/delivery-doctrine.md; a repository profile wins over it)"
    exit 0 ;;
esac

cwd=$(python3 -I -c 'import json,os; print(json.loads(os.environ.get("HOOK_INPUT") or "{}").get("cwd") or "")' 2>/dev/null)
root=$(git -C "${cwd:-.}" rev-parse --show-toplevel 2>/dev/null) || exit 0
profile() { [ -f "$1" ] && [ ! -L "$1" ] && [ ! -L "$(dirname "$1")" ]; }

case "$part" in
repo)
    profile "$root/.claude/delivery-doctrine.md" && show "$root/.claude/delivery-doctrine.md" \
        "Repository profile (.claude/delivery-doctrine.md; wins over the personal profile)"
    ;;
local)
    main=$(git -C "$root" worktree list --porcelain 2>/dev/null | awk 'NR==1 {sub(/^worktree /, ""); path=$0} NR==2 && $0=="bare" {path=""} END {print path}')
    for dir in "$root" ${main:+"$main"}; do
        if profile "$dir/.claude/delivery-doctrine.local.md"; then
            show "$dir/.claude/delivery-doctrine.local.md" \
                "Repository profile (.claude/delivery-doctrine.local.md; wins over every other profile)"
            break
        fi
    done
    ;;
esac
exit 0
