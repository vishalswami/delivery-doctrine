#!/bin/bash
# UserPromptSubmit: asks for a written YES/NO on the doctrine skills that could apply before
# acting, then loading every YES. A written decision per skill makes skill loading reliable
# where a plain reminder does not. Candidates follow the repository's language. A resumed session
# keeps the text of the skills it loaded, so skills loaded from another version of the plugin are
# named, to be loaded again.
# DOCTRINE_SKILL_CHECK=0 turns it off.
export HOOK_INPUT="$(cat)"
[ "${DOCTRINE_SKILL_CHECK:-1}" = "0" ] && exit 0
python3 -I - <<'PY' 2>/dev/null
import json, os, re

ALWAYS = [
    ("grill-fast", "a new feature or plan to agree first, greenfield"),
    ("grill-brownfield", "a new feature or plan to agree first, in existing code"),
    ("thin-slice-planner", "slicing agreed requirements into a plan"),
    ("fast-path", "a small change, bugfix, spike or throwaway"),
    ("test-first", "writing any test or production code"),
    ("systematic-debugging", "a bug, failing test, hang or surprise"),
    ("review-feedback", "acting on review comments"),
    ("execution-hygiene", "running tests, lint or a slow command"),
    ("delivery-loop", "commits and PRs, or running the slice loop"),
]
BY_LANGUAGE = [
    (("go.mod",), [("go-style", "writing Go"), ("go-testing", "writing Go tests")]),
    (("pyproject.toml", "setup.py", "setup.cfg", "requirements.txt"),
     [("python-style", "writing Python"), ("pytest-testing", "writing pytest tests")]),
    (("pom.xml", "build.gradle", "build.gradle.kts"),
     [("readable-java-style", "writing Java"), ("java-domain", "a Java domain and its wiring"),
      ("gwt-testing", "writing JUnit tests"), ("spring-boot", "a Spring Boot service")]),
]


EXTERNAL = re.compile(r"^\s*[-*]\s*(second-reviewer|plan-reviewer|analysis)\s*:\s*(openrouter|openai|codex)/", re.M)


def roots(cwd):
    import subprocess
    found = []
    for args in (["rev-parse", "--show-toplevel"], ["worktree", "list", "--porcelain"]):
        try:
            out = subprocess.run(["git", "-C", cwd] + args, capture_output=True, text=True, timeout=5).stdout
        except Exception:
            continue
        line = out.splitlines()[0] if out else ""
        path = line[len("worktree "):] if line.startswith("worktree ") else line
        if path and path not in found:
            found.append(path)
    return found or [cwd]


def names_external_model(cwd):
    paths = [os.path.expanduser("~/.claude/delivery-doctrine.md")]
    for root in roots(cwd):
        paths += [os.path.join(root, ".claude", "delivery-doctrine.md"),
                  os.path.join(root, ".claude", "delivery-doctrine.local.md")]
    for path in paths:
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                if EXTERNAL.search(f.read(65536)):
                    return True
        except OSError:
            pass
    return False


def candidates(cwd):
    found = list(ALWAYS)
    for markers, skills in BY_LANGUAGE:
        if any(os.path.exists(os.path.join(cwd, m)) for m in markers):
            found += skills
    if names_external_model(cwd):
        found.append(("external-models", "a slice review, the wave plan or a research question a non-Claude model in the profile takes"))
    return found


LOADED = "Base directory for this skill: "


def outdated(transcript):
    here = os.path.realpath(os.environ.get("CLAUDE_PLUGIN_ROOT") or "")
    latest = {}
    try:
        with open(transcript, "rb") as f:
            entries = [line for line in f if LOADED.encode() in line]
    except OSError:
        return []
    for line in entries:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        content = (entry.get("message") or {}).get("content")
        if entry.get("type") == "attachment":
            texts = [s.get("content") for s in (entry.get("attachment") or {}).get("skills") or []]
        elif entry.get("type") == "user" and entry.get("isMeta") and isinstance(content, list):
            texts = [b.get("text") for b in content]
        else:
            continue
        for text in texts:
            found = re.match(re.escape(LOADED) + r"(.+)/skills/([\w-]+)\n", text or "")
            root = os.path.realpath(found[1]) if found else ""
            if found and (root == here or re.search(r"/delivery-doctrine(/[\w.-]+)?$", root)):
                latest[found[2]] = root
    return sorted(name for name, root in latest.items()
                  if root != here and os.path.isdir(os.path.join(here, "skills", name)))


try:
    data = json.loads(os.environ.get("HOOK_INPUT") or "{}")
    prompt = (data.get("prompt") or "").strip()
    if prompt and not prompt.startswith("/"):
        lines = "\n".join(f"- {name}: {when}" for name, when in candidates(data.get("cwd") or os.getcwd()))
        text = ("Skill check (delivery-doctrine). Before any other tool call, write one line\n"
                "`Skills: <name> YES|NO, ...` deciding each candidate below for this message, then load\n"
                "every YES with the Skill tool (delivery-doctrine:<name>). A question or chat that needs\n"
                "no work: write `Skills: none` and answer.\n" + lines)
        try:
            old = outdated(data.get("transcript_path") or "")
        except Exception:
            old = []
        if old:
            text += ("\nThis session holds these skills from another version of the plugin: " + ", ".join(old) + ".\n"
                     "\"Already loaded\" does not count for them: load one again before the next step that uses it.")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}}))
except Exception:
    pass
PY
exit 0
