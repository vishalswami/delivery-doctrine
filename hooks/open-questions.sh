#!/bin/bash
# UserPromptSubmit: while the session's questions file (build-scratch --questions) holds open
# questions, hand them back beside every message and every subagent report, so the reply ends
# with them in full. DOCTRINE_QUESTIONS=0 turns it off.
export HOOK_INPUT="$(cat)"
[ "${DOCTRINE_QUESTIONS:-1}" = "0" ] && exit 0
python3 -I - <<'PY' 2>/dev/null
import json, os, re, subprocess

LIMIT = 7500
try:
    data = json.loads(os.environ.get("HOOK_INPUT") or "{}")
    session = data.get("session_id") or ""
    if re.fullmatch(r"[A-Za-z0-9_-]+", session):
        cwd = data.get("cwd") or "."
        common = subprocess.run(["git", "-C", cwd, "rev-parse", "--git-common-dir"],
                                capture_output=True, text=True, check=True, timeout=5).stdout.strip()
        root = os.path.dirname(os.path.realpath(os.path.join(cwd, common)))
        path = os.path.join(root, ".delivery-doctrine", f"questions-{session}.md")
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read().strip()
        if text:
            raw = text.encode()
            if len(raw) > LIMIT:
                text = raw[:LIMIT].decode("utf-8", "ignore") + "\n[cut here: read the file for the rest]"
            context = (f"Questions still waiting on the user ({path}). First remove from the file any that the "
                       "user's own message answers, sets aside or makes moot; a subagent report or notification answers none. Then end this "
                       "turn's last message with every one left, in full, never as \"still open\" or \"see above\":\n\n"
                       + text)
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": context}},
                             ensure_ascii=False))
except Exception:
    pass
PY
exit 0
