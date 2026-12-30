#!/bin/bash
# UserPromptSubmit: beside every message and every subagent report, name the open questions in the
# session's questions file (build-scratch --questions), so the reply ends with their numbers. A
# reply to an open one asks for it to be closed or revised in that turn; a reply to a settled one
# brings its answer back, so it reopens under its number. With none open, one line says where a
# question goes.
# DOCTRINE_QUESTIONS=0 turns it off.
export HOOK_INPUT="$(cat)"
[ "${DOCTRINE_QUESTIONS:-1}" = "0" ] && exit 0
python3 -I - <<'PY' 2>/dev/null
import json, os, re, subprocess

LIMIT = 6000
try:
    data = json.loads(os.environ.get("HOOK_INPUT") or "{}")
    session = data.get("session_id") or ""
    if re.fullmatch(r"[A-Za-z0-9_-]+", session):
        cwd = data.get("cwd") or "."
        common = subprocess.run(["git", "-C", cwd, "rev-parse", "--git-common-dir"],
                                capture_output=True, text=True, check=True, timeout=5).stdout.strip()
        root = os.path.dirname(os.path.realpath(os.path.join(cwd, common)))
        path = os.path.join(root, ".delivery-doctrine", f"questions-{session}.md")
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                lines = f.read().split("\n")
        except FileNotFoundError:
            lines = [""]
        items, settled, fenced = [], {}, False
        for i, line in enumerate(lines):
            if re.match(r"\s*(```|~~~)", line):
                fenced = not fenced
            elif not fenced and line.strip() == "## Closed":
                settled = {m[1]: re.sub("^- Q", "- ", line).encode()[:300].decode("utf-8", "ignore") for line in lines[i:] if (m := re.match(r"- Q?(\d+) · ", line))}
                break
            elif not fenced and line.startswith("## "):
                items.append("- " + line[3:].strip())
        prompt = data.get("prompt") or ""
        said = [] if prompt.lstrip().startswith("<") else re.findall(r"(?:^|\n|[.;,]\s+|\.\.)\s*\(?[Qq#]?(\d{1,3})(?=[.:),]?(?:\s|$))", prompt)
        again = [settled[n] for n in dict.fromkeys(said) if n in settled][:5]
        opened = {m[1] for item in items if (m := re.match(r"- Q?(\d+) · ", item))}
        loose = re.findall(r"(?<![\w.,:/-])[Qq#]?(\d{1,3})(?=[.:),]?(?:\s|$))", prompt) if {*opened, *settled}.intersection(said) else []
        named = [n for n in dict.fromkeys(loose + said) if n in opened][:10]
        free = f"{lines[0].strip()}. " if re.match(r"Next free: \w+", lines[0]) else ""
        contexts = []
        if again:
            contexts.append("The user's message names a settled point by its number:\n" + "\n".join(again) +
                            "\nUnless that number plainly means something else, they are taking the point up again: `doctrine-question "
                            "revise <number>` with **So far:**, **You said:**, **New:** and, where there is a choice, **Recommended: ...**, also when you research it first, and never a new "
                            "number for it. It stays open until they settle it.")
        if items:
            limit = LIMIT - len("\n".join(again).encode())
            raw = "\n".join(items).encode()
            text = raw[:limit].decode("utf-8", "ignore") + ("\n[cut here: the file has the rest]" if len(raw) > limit else "")
            context = (f"Points open with the user ({path}):\n{text}\n\n{free}The user answers by number (\"1 yes 2 explain more\", "
                       "separated by spaces, lines or dots). Read a point's entry in the file before acting on a reply to it. A clear answer "
                       "closes it (`doctrine-question close 7 \"<answer>\"`); a condition, or a request to explain or research, keeps it "
                       "open under its number, and the result comes back on it (`revise`); a subagent report or notification answers "
                       "none. The number of a settled point opens that point again (`revise`), never a new one. End this turn's last "
                       "message with one line naming every open point, `Open: 7, 8`. Above it, write out only a point that the user "
                       "asks for, or one added or revised this turn when no note said that the panel shows it. Ask nothing in the "
                       "messages before the last one, and number nothing else.")
            contexts.append(context)
        else:
            contexts.append(f"No point is open with the user. {free}What needs their decision (a question, a gate's go-ahead: "
                            "requirements, plan, merge) goes in the queue in the turn it comes up, with `doctrine-question add` "
                            "(`--help` shows its shape), never only in the message. A chat that needs no decision adds none.")
        if named:
            contexts.append(f"The user's message names open points: {', '.join(named)}. (In \"2 30 days\" the 30 is a number inside an "
                            "answer, not a point.) Before this turn ends, `close` each one it settles and `revise` each one it asks "
                            "about or comments on. An explanation in the message alone leaves the panel showing the old text.")
        context = "\n\n".join(contexts)
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": context}},
                         ensure_ascii=False))
except Exception:
    pass
PY
exit 0
