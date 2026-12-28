"""Checks bin/doctrine-wait-run against a fake gh that replays scripted workflow runs.

Each case gives, per target, the runs the fake returns on successive polls (the last one
repeats), and the lines and exit code expected. Run: python3 -I tests/wait_run.py
"""
import json
import os
import stat
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "bin", "doctrine-wait-run")

FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
def value(flag):
    return args[args.index(flag) + 1] if flag in args else None
def fail(message):
    print(message, file=sys.stderr)
    sys.exit(1)
script = json.load(open(os.environ["FAKE_GH_SCRIPT"]))
if value("-R") != script.get("repo"):
    fail("wrong repo " + str(value("-R")))
if args[0] == "api":
    short = args[1].rsplit("/", 1)[1]
    full = script["commits"].get(short)
    if not full:
        fail("gh: No commit found for SHA: " + short + " (HTTP 422)")
    print(full)
    sys.exit(0)
if value("--json") == "jobs":
    print(json.dumps({"jobs": script["jobs"]}))
    sys.exit(0)
key = args[2] if args[:2] == ["run", "view"] else value("--commit") or value("--branch")
count_file = os.path.join(os.environ["FAKE_GH_DIR"], "count-" + key)
n = int(open(count_file).read()) if os.path.exists(count_file) else 0
open(count_file, "w").write(str(n + 1))
state = script[key][min(n, len(script[key]) - 1)]
if state == "error":
    fail("HTTP 502")
if state == "missing":
    fail("failed to get run: HTTP 404: Not Found")
if state == "no workflow":
    fail("could not find any workflows named nope")
if args[1] == "list" and value("--workflow"):
    state = [r for r in state if r["workflowName"] == value("--workflow")]
if args[1] == "list" and value("--event"):
    state = [r for r in state if r["event"] == value("--event")]
print(json.dumps(state[:int(value("--limit") or 20)] if args[1] == "list" else state))
'''


def run_(workflow="Release", status="completed", conclusion="success", number=7, event="push", branch="main"):
    return {"databaseId": number, "workflowName": workflow, "event": event, "status": status,
            "headBranch": branch, "headSha": "5e6f7a8" + "0" * 33,
            "conclusion": conclusion if status == "completed" else "", "url": f"https://x/runs/{number}"}


GOING = run_(status="in_progress")
FULL = "abc1234" + "0" * 33
FAST = ["--interval", "0", "--max", "0.15"]

CASES = [
    ("given_a_run_in_progress_when_it_succeeds_then_success",
     {"7": [GOING, run_()]}, FAST + ["7"], 0, ["7 SUCCESS Release 5e6f7a8 https://x/runs/7"]),
    ("given_a_run_that_fails_when_waiting_then_failed_names_its_failed_jobs",
     {"7": [GOING, run_(conclusion="failure")],
      "jobs": [{"name": "build", "conclusion": "success"}, {"name": "deploy", "conclusion": "failure"}]},
     FAST + ["7"], 0, ["7 FAILED Release (failure: deploy) 5e6f7a8 https://x/runs/7"]),
    ("given_a_cancelled_run_when_waiting_then_failed",
     {"7": [run_(conclusion="cancelled")], "jobs": []}, FAST + ["7"], 0, ["7 FAILED Release (cancelled) 5e6f7a8 https://x/runs/7"]),
    ("given_a_tag_whose_run_appears_late_when_waiting_then_success",
     {"v1.2": [[], [GOING], [run_()]]}, FAST + ["v1.2"], 0, ["v1.2 SUCCESS Release 5e6f7a8 https://x/runs/7"]),
    ("given_a_tag_with_no_run_when_the_grace_passes_then_no_run",
     {"v1.2": [[]]}, FAST + ["--no-run-after", "0", "v1.2"], 0, ["v1.2 NO_RUN"]),
    ("given_a_commit_with_two_workflows_when_one_is_going_then_it_waits_for_both",
     {FULL: [[run_("Build"), run_("Deploy", "queued", number=8)], [run_("Build"), run_("Deploy", number=8)]]},
     FAST + [FULL], 0, [f"{FULL} SUCCESS Build 5e6f7a8 https://x/runs/7", f"{FULL} SUCCESS Deploy 5e6f7a8 https://x/runs/8"]),
    ("given_a_short_sha_when_waiting_then_it_resolves_to_the_full_one",
     {"commits": {"abc1234": FULL}, FULL: [[run_()]]}, FAST + ["abc1234"], 0, ["abc1234 SUCCESS Release 5e6f7a8 https://x/runs/7"]),
    ("given_a_short_sha_of_digits_only_when_no_run_has_that_id_then_it_is_a_commit",
     {"4407274": ["missing"], "commits": {"4407274": FULL}, FULL: [[GOING], [run_()]]}, FAST + ["4407274"], 0,
     ["4407274 SUCCESS Release 5e6f7a8 https://x/runs/7"]),
    ("given_an_unknown_sha_when_waiting_then_exit_4", {"commits": {}}, FAST + ["abc1234"], 4, []),
    ("given_a_workflow_filter_when_another_workflow_is_going_then_it_is_ignored",
     {"v1.2": [[run_("Docs", "queued", number=8), run_()]]}, FAST + ["--workflow", "Release", "v1.2"], 0,
     ["v1.2 SUCCESS Release 5e6f7a8 https://x/runs/7"]),
    ("given_an_older_failed_run_of_the_same_workflow_when_the_newest_passes_then_success",
     {"v1.2": [[run_(number=9), run_(conclusion="failure", number=7)]]}, FAST + ["v1.2"], 0,
     ["v1.2 SUCCESS Release 5e6f7a8 https://x/runs/9"]),
    ("given_two_targets_when_one_fails_then_it_reports_at_once_and_names_the_other",
     {"7": [run_(conclusion="failure")], "8": [run_("Deploy", "in_progress", number=8)], "jobs": []},
     FAST + ["7", "8"], 0, ["7 FAILED Release (failure) 5e6f7a8 https://x/runs/7", "8 still waiting (Deploy in_progress)"]),
    ("given_two_targets_when_one_succeeds_then_it_waits_for_the_other",
     {"7": [run_()], "8": [run_("Deploy", "queued", number=8), run_("Deploy", number=8)]},
     FAST + ["7", "8"], 0, ["7 SUCCESS Release 5e6f7a8 https://x/runs/7", "8 SUCCESS Deploy 5e6f7a8 https://x/runs/8"]),
    ("given_a_skipped_run_when_waiting_then_success_says_so",
     {"7": [run_(conclusion="skipped")]}, FAST + ["7"], 0, ["7 SUCCESS Release (skipped) 5e6f7a8 https://x/runs/7"]),
    ("given_a_run_url_when_waiting_then_its_repository_is_used",
     {"repo": "github.com/octo/app", "7": [run_()]}, FAST + ["https://github.com/octo/app/actions/runs/7/job/3"], 0,
     ["7 SUCCESS Release 5e6f7a8 https://x/runs/7"]),
    ("given_a_run_that_never_ends_when_max_passes_then_timeout",
     {"7": [GOING]}, FAST + ["--max", "0", "7"], 3,
     ["TIMEOUT after 0 min", "7 still waiting (Release in_progress)"]),
    ("given_a_deploy_held_for_approval_when_waiting_then_it_reports_at_once",
     {"7": [GOING, run_(status="waiting")], "8": [run_("Deploy", "queued", number=8)]}, FAST + ["7", "8"], 0,
     ["7 HELD Release 5e6f7a8 https://x/runs/7", "8 still waiting (Deploy queued)"]),
    ("given_a_commit_with_many_other_runs_when_waiting_then_its_push_build_is_followed",
     {FULL: [[run_("Triage", number=100 + i, event="issues") for i in range(60)] + [run_("Build", "queued")],
             [run_("Triage", conclusion="failure", number=200, event="issues"), run_("Build")]]},
     FAST + [FULL], 0, [f"{FULL} SUCCESS Build 5e6f7a8 https://x/runs/7"]),
    ("given_a_merge_queue_commit_when_its_push_build_is_not_there_yet_then_it_waits",
     {FULL: [[run_("Build", number=5, event="merge_group")], [run_("Build", number=5, event="merge_group"), run_("Build")]]},
     FAST + [FULL], 0, [f"{FULL} SUCCESS Build 5e6f7a8 https://x/runs/7"]),
    ("given_an_event_filter_when_waiting_on_a_commit_then_that_event_is_followed",
     {FULL: [[run_("Nightly", number=5, event="schedule"), run_("Build", "queued")]]},
     FAST + ["--event", "schedule", FULL], 0, [f"{FULL} SUCCESS Nightly 5e6f7a8 https://x/runs/5"]),
    ("given_the_same_workflow_on_main_and_a_tag_when_one_failed_then_it_is_not_hidden",
     {FULL: [[run_(number=9, branch="v1.2"), run_(conclusion="failure", number=7)]], "jobs": []},
     FAST + [FULL], 0, [f"{FULL} FAILED Release (failure) 5e6f7a8 https://x/runs/7"]),
    ("given_a_passing_error_when_waiting_then_it_retries",
     {"7": ["error", "error", run_()]}, FAST + ["7"], 0, ["7 SUCCESS Release 5e6f7a8 https://x/runs/7"]),
    ("given_errors_that_persist_when_waiting_then_exit_4", {"7": ["error"]}, FAST + ["7"], 4, []),
    ("given_a_run_that_does_not_exist_when_waiting_then_exit_4_at_once",
     {"7": ["missing", run_()]}, FAST + ["7"], 4, []),
    ("given_an_unknown_workflow_when_waiting_then_exit_4_at_once",
     {"v1.2": ["no workflow", [run_()]]}, FAST + ["--workflow", "nope", "v1.2"], 4, []),
    ("given_no_target_when_started_then_usage", {}, [], 2, []),
    ("given_a_negative_interval_when_started_then_usage", {}, ["--interval", "-1", "7"], 2, []),
]


def check(root, bindir, name, script, args, want_code, want_lines):
    with tempfile.TemporaryDirectory(dir=root) as case:
        path = os.path.join(case, "script.json")
        with open(path, "w") as f:
            json.dump(script, f)
        env = {"PATH": bindir + os.pathsep + os.environ["PATH"], "FAKE_GH_SCRIPT": path,
               "FAKE_GH_DIR": case, "HOME": case}
        done = subprocess.run(["bash", SCRIPT, *args], capture_output=True, text=True, env=env, timeout=60)
    lines = done.stdout.strip().splitlines()
    if (done.returncode, lines) == (want_code, want_lines):
        return None
    return f"{name}: exit {done.returncode} {lines}, expected {want_code} {want_lines}; err={done.stderr.strip()[-200:]}"


def main():
    with tempfile.TemporaryDirectory() as root:
        bindir = os.path.join(root, "bin")
        os.makedirs(bindir)
        fake = os.path.join(bindir, "gh")
        with open(fake, "w") as f:
            f.write(FAKE_GH)
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
        with ThreadPoolExecutor(4) as pool:
            failures = [f for f in pool.map(lambda case: check(root, bindir, *case), CASES) if f]
    for failure in failures:
        print(failure)
    print(f"{len(CASES)} cases, {len(failures)} failures")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
