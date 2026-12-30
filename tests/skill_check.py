"""Checks hooks/skill-check.sh: the skills it asks about, and the note on skills this session
loaded from another version of the plugin. Run: python3 -I tests/skill_check.py
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(ROOT, "hooks", "skill-check.sh")
OLD = "/cache/delivery-doctrine/delivery-doctrine/0.1.0"
NOTE = "another version of the plugin"


def body(root, name):
    return f"Base directory for this skill: {root}/skills/{name}\n\n# {name}\nrules"


def loaded(root, name):
    return {"type": "user", "isMeta": True, "message": {"content": [{"type": "text", "text": body(root, name)}]}}


def carried(root, *names):
    return {"type": "attachment", "attachment": {"type": "invoked_skills", "skills": [
        {"name": f"delivery-doctrine:{n}", "content": body(root, n)} for n in names]}}


def quoted(root, name):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "content": body(root, name)}]}}


def hook(top, entries=None, prompt="hello", raw="", **env):
    path = os.path.join(top, "transcript.jsonl")
    data = {"cwd": top, "prompt": prompt}
    if entries is not None:
        with open(path, "w") as f:
            f.write(raw + "".join(json.dumps(e) + "\n" for e in entries))
        data["transcript_path"] = path
    done = subprocess.run(["bash", HOOK], input=json.dumps(data), capture_output=True, text=True,
                          env={**os.environ, "HOME": top, "CLAUDE_PLUGIN_ROOT": ROOT, **env})
    out = done.stdout.strip()
    return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""


def main():
    checks, failures = [], []

    def expect(name, ok, detail=""):
        checks.append(name)
        if not ok:
            failures.append(f"{name}: {detail!r}")

    with tempfile.TemporaryDirectory() as top:
        top = os.path.realpath(top)

        def stale(entries, **kw):
            text = hook(top, entries, **kw)
            return text.split(NOTE)[1] if NOTE in text else ""

        text = hook(top)
        expect("given_no_transcript_when_a_message_arrives_then_the_skills_are_asked_about", "- test-first: " in text and NOTE not in text, text)
        text = hook(top, prompt="/compact")
        expect("given_a_slash_command_when_it_arrives_then_nothing_is_added", text == "", text)
        text = hook(top, [loaded(OLD, "test-first")], DOCTRINE_SKILL_CHECK="0")
        expect("given_the_switch_is_off_when_a_message_arrives_then_nothing_is_added", text == "", text)

        got = stale([loaded(OLD, "delivery-loop"), loaded(ROOT, "test-first")])
        expect("given_a_skill_from_an_older_version_when_a_message_arrives_then_only_it_is_named", "delivery-loop" in got and "test-first" not in got, got)
        got = stale([loaded(OLD, "delivery-loop"), carried(OLD, "delivery-loop", "close-out")])
        expect("given_old_skills_carried_over_a_compaction_when_a_message_arrives_then_each_is_named_once",
               got.count("delivery-loop") == 1 and "close-out" in got, got)
        got = stale([loaded(OLD, "delivery-loop"), loaded(ROOT, "delivery-loop")])
        expect("given_an_old_skill_loaded_again_when_a_message_arrives_then_it_is_not_named", got == "", got)
        got = stale([loaded(ROOT, "delivery-loop"), carried(OLD, "delivery-loop")])
        expect("given_a_compaction_brought_the_old_text_back_when_a_message_arrives_then_it_is_named", "delivery-loop" in got, got)
        got = stale([quoted(OLD, "delivery-loop")])
        expect("given_only_a_tool_result_quotes_an_old_skill_when_a_message_arrives_then_it_is_not_named", got == "", got)
        got = stale([loaded("/cache/other/other/1.0", "test-first"), loaded(OLD, "gone-skill")])
        expect("given_another_plugins_skill_or_one_that_no_longer_exists_when_a_message_arrives_then_neither_is_named", got == "", got)
        fork = os.path.join(top, "fork")
        os.makedirs(os.path.join(fork, "skills", "delivery-loop"))
        got = stale([loaded(OLD, "delivery-loop"), loaded(fork, "delivery-loop")], CLAUDE_PLUGIN_ROOT=fork)
        expect("given_a_plugin_folder_with_another_name_when_its_skill_is_loaded_again_then_it_is_not_named", got == "", got)
        got = stale([loaded("/work/delivery-doctrine/vendor/other", "test-first")])
        expect("given_another_plugin_below_a_folder_of_that_name_when_a_message_arrives_then_it_is_not_named", got == "", got)
        for name, odd in (("a_list", [body(OLD, "x")]), ("a_message_that_is_text", {"type": "user", "isMeta": True, "message": body(OLD, "x")}),
                          ("a_block_that_is_text", {"type": "user", "isMeta": True, "message": {"content": [body(OLD, "x")]}})):
            text = hook(top, [odd])
            expect(f"given_{name}_in_the_transcript_when_a_message_arrives_then_the_skills_are_still_asked_about", "- test-first: " in text, text)
        got = stale([loaded(OLD, "delivery-loop")], raw='{"broken Base directory for this skill: \n')
        expect("given_a_broken_transcript_line_when_a_message_arrives_then_the_rest_is_read", "delivery-loop" in got, got)
    for failure in failures:
        print(failure)
    print(f"{len(checks)} checks, {len(failures)} failures")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
