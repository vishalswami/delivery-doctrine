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
QUEUE = "Next free: 9\n\n## 7 · Merge S3 first?\nlong detail\n```\n## not one\n```\n\n## 8 · Ship?\nmore\n\n## Closed\n- 6 · Old? -> yes\n"


def git(where, *args):
    subprocess.run(["git", "-C", where, "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True, capture_output=True)


def path_for(where, session="s1", args=("--questions",)):
    env = dict(os.environ)
    env.pop("CLAUDE_CODE_SESSION_ID", None)
    if session:
        env["CLAUDE_CODE_SESSION_ID"] = session
    return subprocess.run([SCRATCH, *args], cwd=where, env=env, capture_output=True, text=True)


def hook(where, session="s1", prompt="hello", **env):
    done = subprocess.run(["bash", HOOK], input=json.dumps({"session_id": session, "cwd": where, "prompt": prompt}), capture_output=True,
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

        code, text = hook(repo)
        expect("given_no_file_when_a_message_arrives_then_one_short_line_says_where_a_question_goes",
               code == 0 and "No point is open" in text and "doctrine-question add" in text and len(text) < 420, text)
        os.makedirs(os.path.dirname(want), exist_ok=True)
        with open(want, "w") as f:
            f.write(" \n")
        code, text = hook(repo)
        expect("given_an_empty_file_when_a_message_arrives_then_one_short_line_says_where_a_question_goes",
               code == 0 and "No point is open" in text and "doctrine-question add" in text, text)
        with open(want, "w") as f:
            f.write(QUEUE)
        for name, where in (("repo", repo), ("worktree", tree)):
            code, text = hook(where)
            expect(f"given_an_open_question_when_a_message_arrives_in_the_{name}_then_one_line_each_and_the_next_number_are_added",
                   code == 0 and "- 7 · Merge S3 first?\n- 8 · Ship?\n" in text and "Next free: 9" in text and want in text
                   and not any(s in text for s in ("long detail", "not one", "Old?")), text)
        for name, prompt in (("first", "6 yes but also a cloud way"), ("on_a_later_line", "7 fine\n6 research this"), ("after_dots", "7 fine ... 6 but why"), ("after_a_full_stop", "7 fine. 6 but why"), ("after_a_comma", "7 fine, 6 but why"), ("with_a_comma", "6, yes but"), ("with_a_q", "Q6 yes but"), ("with_a_hash", "#6 yes but"), ("in_brackets", "(6) yes but")):
            code, text = hook(repo, prompt=prompt)
            expect(f"given_a_settled_number_{name}_when_the_user_replies_then_its_answer_and_how_to_reopen_it_are_added",
                   "- 6 · Old? -> yes" in text and "revise" in text, text)
        for name, prompt in (("no_number", "yes but why"), ("a_number_inside_a_sentence", "7 takes 6 days"), ("a_count", "6,400 rows"), ("a_decimal", "6.5 seconds is slow"), ("a_time", "6:30 works"), ("an_address", "6.0.0.1 refuses"), ("a_subagent_report", "<task-notification>\n6 done")):
            code, text = hook(repo, prompt=prompt)
            expect(f"given_{name}_when_a_message_arrives_then_no_settled_point_is_added", "Old?" not in text and "7 · Merge" in text, text)
        for name, prompt, named in (("one", "7 who made this table", "7"), ("two", "8 yes 7 explain more", "8, 7"), ("one_after_a_settled_one_on_its_line", "6 yes but why\n7 fine", "7"),
                                    ("one_after_a_settled_one", "6 yes 7 explain more", "7"), ("two_with_dots_and_no_space", "7 fine..8 but why", "7, 8")):
            code, text = hook(repo, prompt=prompt)
            expect(f"given_{name}_open_when_the_user_replies_then_the_lead_is_told_to_close_or_revise_it_this_turn",
                   f"message names open points: {named}. " in text, text)
        code, text = hook(repo, prompt="7 yes, give it 8 days")
        expect("given_an_open_number_inside_an_answer_when_the_user_replies_then_the_lead_is_told_it_may_not_be_a_point",
               "a number inside an answer" in text, text)
        for name, prompt in (("no_number", "sounds good"), ("a_settled_number", "6 yes but why"), ("a_subagent_report", "<task-notification>\n7 done")):
            code, text = hook(repo, prompt=prompt)
            expect(f"given_{name}_when_a_message_arrives_then_no_open_point_is_said_to_be_named", "message names open points" not in text and "7 · Merge" in text, text)
        with open(want, "w") as f:
            f.write("Next free: 9\n\n## Closed\n- 8 · Ship? -> yes\n")
        code, text = hook(repo)
        expect("given_only_closed_questions_when_a_message_arrives_then_the_short_line_has_the_next_number_and_no_old_answer",
               "No point is open" in text and "Next free: 9" in text and "Ship?" not in text, text)
        code, text = hook(repo, prompt="8 yes but not today")
        expect("given_only_closed_questions_when_the_user_replies_to_one_then_it_is_added", "- 8 · Ship? -> yes" in text and "revise" in text, text)
        with open(want, "w") as f:
            f.write("## Merge order\nold shape\n")
        code, text = hook(repo)
        expect("given_an_older_file_without_numbers_when_a_message_arrives_then_its_heading_is_added", "- Merge order\n" in text, text)
        code, text = hook(repo, session="s2")
        expect("given_another_sessions_question_when_a_message_arrives_then_it_is_not_shown", "No point is open" in text and "Merge order" not in text, text)
        got = hook(repo, DOCTRINE_QUESTIONS="0")
        expect("given_the_switch_is_off_when_a_message_arrives_then_nothing_is_added", got == (0, ""), got)
        got = hook(repo, session="../questions-s1")
        expect("given_a_session_id_that_is_a_path_when_a_message_arrives_then_nothing_is_added", got == (0, ""), got)
        with open(want, "w") as f:
            f.write("".join(f"## {n} · {'é' * 200}\nbody\n" for n in range(1, 60)))
        code, text = hook(repo)
        expect("given_a_very_long_file_when_a_message_arrives_then_the_text_stays_under_the_hook_cap",
               0 < hook.size < 9000 and want in text, hook.size)
        with open(want, "a") as f:
            f.write("\n## Closed\n" + "".join(f"- {n} · {'問' * 200} -> {'答' * 300}\n" for n in range(90, 96)))
        code, text = hook(repo, prompt="\n".join(f"{n} yes but" for n in range(90, 96)))
        expect("given_a_very_long_file_when_the_user_names_settled_points_then_the_text_stays_under_the_hook_cap",
               0 < hook.size < 9000 and "- 90 · " in text and "Open: 7, 8" in text, hook.size)
        with open(want, "w") as f:
            f.write("".join(f"## {n} · Is \"{n}\" the \"right\" one?\nbody\n" for n in range(1, 240)))
        code, text = hook(repo, prompt=" ".join(f"{n} yes" for n in range(1, 240)))
        expect("given_a_very_long_file_when_the_user_names_every_point_then_the_text_stays_under_the_hook_cap",
               0 < hook.size < 9000 and "message names open points: 1, 2, " in text, hook.size)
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
