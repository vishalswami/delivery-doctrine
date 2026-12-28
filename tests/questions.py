"""Checks the open-questions file: the path bin/build-scratch --questions prints and what
hooks/open-questions.sh adds beside a message. Run: python3 -I tests/questions.py
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRATCH = os.path.join(ROOT, "bin", "build-scratch")
HOOK = os.path.join(ROOT, "hooks", "open-questions.sh")
QUESTION = "## Merge order\nS3 before S4? Options: a, b. Recommended: a.\n"


def git(where, *args):
    subprocess.run(["git", "-C", where, "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True, capture_output=True)


def path_for(where, session="s1", args=("--questions",)):
    env = dict(os.environ)
    env.pop("CLAUDE_CODE_SESSION_ID", None)
    if session:
        env["CLAUDE_CODE_SESSION_ID"] = session
    return subprocess.run([SCRATCH, *args], cwd=where, env=env, capture_output=True, text=True)


def hook(where, session="s1", **env):
    done = subprocess.run(["bash", HOOK], input=json.dumps({"session_id": session, "cwd": where}), capture_output=True,
                          text=True, env={**os.environ, **env})
    out = done.stdout.strip()
    hook.size = len(done.stdout.encode())
    return done.returncode, json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""


def main():
    failures = []

    def expect(name, ok, detail=""):
        checks.append(name)
        if not ok:
            failures.append(f"{name}: {detail!r}")

    checks = []
    with tempfile.TemporaryDirectory() as top:
        top = os.path.realpath(top)
        repo, tree, plain = (os.path.join(top, d) for d in ("repo", "tree", "plain"))
        os.makedirs(repo)
        os.makedirs(plain)
        git(repo, "init", "-q")
        git(repo, "commit", "-q", "--allow-empty", "-m", "x")
        git(repo, "worktree", "add", "-q", tree)
        want = os.path.join(repo, ".delivery-doctrine", "questions-s1.md")

        done = path_for(repo)
        expect("given_a_session_when_asking_for_the_path_then_it_is_in_the_scratch_root", done.stdout.strip() == want, done)
        done = path_for(tree)
        expect("given_a_worktree_when_asking_for_the_path_then_it_is_in_the_main_checkout", done.stdout.strip() == want, done)
        done = path_for(repo, session=None)
        expect("given_no_session_id_when_asking_for_the_path_then_exit_2", done.returncode == 2 and not done.stdout, done)
        status = subprocess.run(["git", "-C", repo, "status", "--porcelain"], capture_output=True, text=True).stdout
        expect("given_the_path_was_made_when_checking_git_then_nothing_shows", status == "", status)

        got = hook(repo)
        expect("given_no_file_when_a_message_arrives_then_nothing_is_added", got == (0, ""), got)
        os.makedirs(os.path.dirname(want), exist_ok=True)
        with open(want, "w") as f:
            f.write(" \n")
        got = hook(repo)
        expect("given_an_empty_file_when_a_message_arrives_then_nothing_is_added", got == (0, ""), got)
        with open(want, "w") as f:
            f.write(QUESTION)
        for name, where in (("repo", repo), ("worktree", tree)):
            code, text = hook(where)
            expect(f"given_an_open_question_when_a_message_arrives_in_the_{name}_then_it_is_added_whole",
                   code == 0 and QUESTION.strip() in text and want in text, text)
        got = hook(repo, session="s2")
        expect("given_another_sessions_question_when_a_message_arrives_then_nothing_is_added", got == (0, ""), got)
        got = hook(repo, DOCTRINE_QUESTIONS="0")
        expect("given_the_switch_is_off_when_a_message_arrives_then_nothing_is_added", got == (0, ""), got)
        got = hook(repo, session="../questions-s1")
        expect("given_a_session_id_that_is_a_path_when_a_message_arrives_then_nothing_is_added", got == (0, ""), got)
        with open(want, "w") as f:
            f.write("é" * 20000)
        code, text = hook(repo)
        expect("given_a_very_long_file_when_a_message_arrives_then_the_text_stays_under_the_hook_cap",
               0 < hook.size < 9000 and want in text, hook.size)
        got = hook(plain)
        expect("given_no_repository_when_a_message_arrives_then_nothing_is_added", got == (0, ""), got)
        os.makedirs(os.path.join(repo, ".delivery-doctrine", "2026-spec"))
        done = path_for(repo, args=())
        expect("given_a_questions_file_when_naming_no_spec_folder_then_the_one_scratch_dir_is_found",
               done.stdout.strip().endswith("2026-spec"), done)
    for failure in failures:
        print(failure)
    print(f"{len(checks)} checks, {len(failures)} failures")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
