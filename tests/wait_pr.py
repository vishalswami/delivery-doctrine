"""Checks bin/doctrine-wait-pr against a fake gh that replays scripted PR states.

Each case gives, per PR number, the states the fake returns on successive polls (the last
one repeats), and the lines and exit code expected. Run: python3 -I tests/wait_pr.py
"""
import json
import os
import stat
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "bin", "doctrine-wait-pr")

FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
if args[:2] == ["repo", "view"]:
    print(json.dumps({"owner": {"login": "octo"}, "name": "app"}))
    sys.exit(0)
number = next(a.split("=", 1)[1] for a in args if a.startswith("number="))
script = json.load(open(os.environ["FAKE_GH_SCRIPT"]))[number]
count_file = os.path.join(os.environ["FAKE_GH_DIR"], "count-" + number)
n = int(open(count_file).read()) if os.path.exists(count_file) else 0
open(count_file, "w").write(str(n + 1))
state = script[min(n, len(script) - 1)]
if state == "error":
    print("HTTP 502", file=sys.stderr)
    sys.exit(1)
if state == "missing":
    print("GraphQL: Could not resolve to a PullRequest with the number of " + number + ".", file=sys.stderr)
    sys.exit(1)
rate = state.pop("_rate", 4000)
print(json.dumps({"data": {"rateLimit": {"remaining": rate}, "repository": {"pullRequest": state}}}))
'''


def pr(state="OPEN", mergeable="MERGEABLE", queued=False, auto=False, activity=0, rollup=None, checks=(),
       head="abc", review=None, threads=(), unresolved=0):
    return {
        "state": state, "mergeable": mergeable, "isInMergeQueue": queued, "reviewDecision": review,
        "autoMergeRequest": {"enabledAt": "t"} if auto else None,
        "reviews": {"totalCount": activity}, "comments": {"totalCount": 0},
        "reviewThreads": {"nodes": [{"isResolved": i >= unresolved, "comments": {"totalCount": n}}
                                    for i, n in enumerate(threads)]},
        "commits": {"nodes": [{"commit": {"oid": head, "statusCheckRollup":
                    {"state": rollup, "contexts": {"nodes": list(checks)}} if rollup else None}}]},
    }


def run_(name, status="COMPLETED", conclusion="SUCCESS"):
    return {"__typename": "CheckRun", "name": name, "status": status, "conclusion": conclusion,
            "detailsUrl": f"https://ci/{name}"}


PENDING = pr(rollup="PENDING", checks=[run_("build"), run_("lint", "IN_PROGRESS", None)])
GREEN_PR = pr(rollup="SUCCESS", checks=[run_("build")])
FAST = ["--interval", "0", "--settle", "0"]

CASES = [
    ("failed check", {"12": [PENDING, pr(rollup="FAILURE", checks=[run_("build"), run_("lint", conclusion="FAILURE")])]},
     FAST + ["12"], 0, ["#12 CHECK_FAILED lint https://ci/lint"]),
    ("status context failure", {"12": [pr(rollup="FAILURE", checks=[
        {"__typename": "StatusContext", "context": "ci/legacy", "state": "ERROR", "targetUrl": "https://ci/l"}])]},
     FAST + ["12"], 0, ["#12 CHECK_FAILED ci/legacy https://ci/l"]),
    ("merged", {"12": [PENDING, pr(state="MERGED")]}, FAST + ["12"], 0, ["#12 MERGED"]),
    ("closed", {"12": [pr(state="CLOSED")]}, FAST + ["12"], 0, ["#12 CLOSED"]),
    ("conflict", {"12": [PENDING, pr(mergeable="CONFLICTING", rollup="PENDING")]}, FAST + ["12"], 0, ["#12 CONFLICT"]),
    ("unknown mergeable is not a conflict", {"12": [pr(mergeable="UNKNOWN", rollup="PENDING", checks=[run_("b", "QUEUED", None)])]},
     ["--interval", "0", "--max", "0", "12"], 3, ["TIMEOUT after 0 min; still waiting: #12 (checks 0/1 done)"]),
    ("dequeued", {"12": [pr(queued=True, auto=True, rollup="PENDING"), pr(rollup="PENDING", checks=[run_("b", "QUEUED", None)])]},
     FAST + ["12"], 0, ["#12 DEQUEUED"]),
    ("auto-merge turned off", {"12": [pr(auto=True, rollup="PENDING"), pr(rollup="PENDING", checks=[run_("b", "QUEUED", None)])]},
     FAST + ["12"], 0, ["#12 AUTO_MERGE_OFF"]),
    ("green without auto-merge", {"12": [PENDING, pr(rollup="SUCCESS", checks=[run_("build")])]}, FAST + ["12"], 0, ["#12 GREEN (no required review)"]),
    ("green with auto-merge waits for the merge", {"12": [pr(auto=True, rollup="SUCCESS", checks=[run_("build")]), pr(state="MERGED")]},
     FAST + ["12"], 0, ["#12 MERGED"]),
    ("new review", {"12": [PENDING, pr(rollup="PENDING", activity=2, checks=[run_("b", "QUEUED", None)])]},
     FAST + ["12"], 0, ["#12 REVIEW 2 new"]),
    ("review waits to settle", {"12": [PENDING, pr(rollup="PENDING", activity=1, checks=[run_("b", "QUEUED", None)])]},
     ["--interval", "0", "--settle", "3600", "--max", "0.001", "12"], 3, None),
    ("review reported with a failure", {"12": [PENDING, pr(rollup="FAILURE", activity=1, checks=[run_("lint", conclusion="FAILURE")])]},
     ["--interval", "0", "--settle", "3600", "12"], 0, ["#12 CHECK_FAILED lint https://ci/lint", "#12 REVIEW 1 new"]),
    ("no checks", {"12": [pr()]}, FAST + ["--no-checks-after", "0", "12"], 0, ["#12 NO_CHECKS"]),
    ("no checks yet is not an event", {"12": [pr()]}, ["--interval", "0", "--max", "0", "12"], 3,
     ["TIMEOUT after 0 min; still waiting: #12 (no checks yet)"]),
    ("first event across PRs", {"12": [PENDING], "13": [PENDING, pr(state="MERGED")]}, FAST + ["12", "13"], 0,
     ["#13 MERGED", "#12 still waiting (checks 1/2 done)"]),
    ("PR URL", {"7": [pr(state="MERGED")]}, FAST + ["https://github.com/octo/app/pull/7"], 0, ["#7 MERGED"]),
    ("transient gh errors", {"12": ["error", "error", pr(state="MERGED")]}, FAST + ["12"], 0, ["#12 MERGED"]),
    ("gh keeps failing", {"12": ["error"]}, FAST + ["12"], 4, []),
    ("bad PR", {}, FAST + ["main"], 2, []),
    ("unnamed failure", {"12": [pr(rollup="FAILURE", checks=[run_("build")])]}, FAST + ["12"], 0,
     ["#12 CHECK_FAILED (unnamed; see gh pr checks 12)"]),
    ("stale check", {"12": [pr(rollup="FAILURE", checks=[run_("lint", conclusion="STALE")])]}, FAST + ["12"], 0,
     ["#12 CHECK_FAILED lint https://ci/lint"]),
    ("cancelled run beside a success of the same name is superseded",
     {"12": [pr(rollup="SUCCESS", checks=[run_("Review PR", conclusion="CANCELLED"), run_("Review PR", conclusion="SKIPPED"),
                                          run_("Review PR", conclusion="CANCELLED"), run_("Review PR")])]},
     FAST + ["12"], 0, ["#12 GREEN (no required review)"]),
    ("cancelled run beside a run still going is not a failure yet",
     {"12": [pr(rollup="PENDING", checks=[run_("Review PR", conclusion="CANCELLED"), run_("Review PR", "IN_PROGRESS", None)])]},
     ["--interval", "0", "--max", "0", "12"], 3, ["TIMEOUT after 0 min; still waiting: #12 (checks 1/2 done)"]),
    ("lone cancelled run is a failure", {"12": [pr(rollup="FAILURE", checks=[run_("Review PR", conclusion="CANCELLED")])]},
     FAST + ["12"], 0, ["#12 CHECK_FAILED Review PR https://ci/Review PR"]),
    ("cancelled run is not superseded by a success of another name",
     {"12": [pr(rollup="FAILURE", checks=[run_("A", conclusion="CANCELLED"), run_("B")])]},
     FAST + ["12"], 0, ["#12 CHECK_FAILED A https://ci/A"]),
    ("cancelled run beside a skipped run only is a failure",
     {"12": [pr(rollup="FAILURE", checks=[run_("A", conclusion="CANCELLED"), run_("A", conclusion="SKIPPED")])]},
     FAST + ["12"], 0, ["#12 CHECK_FAILED A https://ci/A"]),
    ("cancelled run beside a later failure of the same check is one line",
     {"12": [pr(rollup="FAILURE", checks=[run_("A", conclusion="CANCELLED"), run_("A", conclusion="FAILURE")])]},
     FAST + ["12"], 0, ["#12 CHECK_FAILED A https://ci/A"]),
    ("two cancelled runs with no success are one line",
     {"12": [pr(rollup="FAILURE", checks=[run_("A", conclusion="CANCELLED"), run_("A", conclusion="CANCELLED")])]},
     FAST + ["12"], 0, ["#12 CHECK_FAILED A https://ci/A"]),
    ("cancelled run on a green commit is not a failure",
     {"12": [pr(rollup="SUCCESS", checks=[run_("Review PR", conclusion="CANCELLED"), run_("Review PR", conclusion="SKIPPED")])]},
     FAST + ["12"], 0, ["#12 GREEN (no required review)"]),
    ("failure beside a success of the same name is still a failure",
     {"12": [pr(rollup="FAILURE", checks=[run_("A", conclusion="FAILURE"), run_("A")])]},
     FAST + ["12"], 0, ["#12 CHECK_FAILED A https://ci/A"]),
    ("skip-green leaves out a PR already green", {"12": [GREEN_PR]}, ["--interval", "0", "--max", "0", "--skip-green", "12"], 3,
     ["TIMEOUT after 0 min; still waiting: #12 (green)"]),
    ("skip-green still reports a PR that turns green", {"12": [PENDING, GREEN_PR]}, FAST + ["--skip-green", "12"], 0, ["#12 GREEN (no required review)"]),
    ("skip-green ends at a new push", {"12": [GREEN_PR, pr(rollup="PENDING", head="def", checks=[run_("b", "QUEUED", None)]),
                                              pr(rollup="SUCCESS", head="def", checks=[run_("b")])]},
     FAST + ["--skip-green", "12"], 0, ["#12 GREEN (no required review)"]),
    ("skip-green still reports a review", {"12": [GREEN_PR, pr(rollup="SUCCESS", activity=1, checks=[run_("b")])]},
     FAST + ["--skip-green", "12"], 0, ["#12 REVIEW 1 new"]),
    ("auto-merge waiting on a review counts as green", {"12": [pr(auto=True, rollup="SUCCESS", review="REVIEW_REQUIRED", checks=[run_("b")])]},
     FAST + ["12"], 0, ["#12 GREEN (review required; auto-merge waits on a review)"]),
    ("settle is quiet time", {"12": [pr(rollup="PENDING", activity=n, checks=[run_("b", "QUEUED", None)]) for n in range(8)]},
     ["--interval", "0.05", "--settle", "1", "12"], 0, ["#12 REVIEW 7 new"]),
    ("a new push restarts the no-checks grace", {"12": [PENDING] * 4 + [pr(head="def"), pr(rollup="PENDING", head="def", checks=[run_("b", "QUEUED", None)])]},
     ["--interval", "0.05", "--no-checks-after", "0.15", "--max", "0.05", "12"], 3, None),
    ("review thread comments count", {"12": [PENDING, pr(rollup="PENDING", threads=(2, 1), checks=[run_("b", "QUEUED", None)])]},
     FAST + ["12"], 0, ["#12 REVIEW 3 new"]),
    ("expected status is not done", {"12": [pr(rollup="PENDING", checks=[
        {"__typename": "StatusContext", "context": "ci/x", "state": "EXPECTED", "targetUrl": ""}])]},
     ["--interval", "0", "--max", "0", "12"], 3, ["TIMEOUT after 0 min; still waiting: #12 (checks 0/1 done)"]),
    ("missing PR fails at once", {"999": ["missing"]}, FAST + ["999"], 4, []),
    ("a review is reported with GREEN before it settles",
     {"12": [PENDING, pr(rollup="SUCCESS", activity=1, checks=[run_("build")])]},
     ["--interval", "0", "--settle", "3600", "12"], 0, ["#12 REVIEW 1 new", "#12 GREEN (no required review)"]),
    ("an unsettled review on another PR is reported when the waiter exits",
     {"12": [PENDING, pr(rollup="PENDING", activity=1, checks=[run_("b", "QUEUED", None)])],
      "13": [PENDING, PENDING, pr(state="MERGED")]},
     ["--interval", "0", "--settle", "3600", "12", "13"], 0, ["#13 MERGED", "#12 REVIEW 1 new"]),
    ("an unsettled review is reported at a timeout",
     {"12": [PENDING, pr(rollup="PENDING", activity=1, checks=[run_("b", "QUEUED", None)])]},
     ["--interval", "0.01", "--settle", "3600", "--max", "0.02", "12"], 3,
     ["#12 REVIEW 1 new", "TIMEOUT after 0.02 min; still waiting: #12 (checks 0/1 done)"]),
    ("an unsettled review is reported with NO_CHECKS", {"12": [pr(), pr(activity=1)]},
     ["--interval", "0.15", "--settle", "3600", "--no-checks-after", "0.2", "12"], 0, ["#12 REVIEW 1 new", "#12 NO_CHECKS"]),
    ("an unsettled review with GREEN keeps the auto-merge note",
     {"12": [PENDING, pr(auto=True, rollup="SUCCESS", review="REVIEW_REQUIRED", activity=1, checks=[run_("b")])]},
     ["--interval", "0", "--settle", "3600", "12"], 0, ["#12 REVIEW 1 new", "#12 GREEN (review required; auto-merge waits on a review)"]),
    ("green names the review decision and unresolved threads",
     {"12": [pr(rollup="SUCCESS", review="APPROVED", threads=(1, 1, 1), unresolved=2, checks=[run_("b")])]},
     FAST + ["12"], 0, ["#12 GREEN (approved; 2 unresolved threads)"]),
    ("green with changes requested and one unresolved thread",
     {"12": [pr(rollup="SUCCESS", review="CHANGES_REQUESTED", threads=(1,), unresolved=1, checks=[run_("b")])]},
     FAST + ["12"], 0, ["#12 GREEN (changes requested; 1 unresolved thread)"]),
    ("an overall failure from a superseded cancelled run alone is green",
     {"12": [pr(rollup="FAILURE", review="APPROVED", checks=[run_("build"), run_("Review PR", conclusion="CANCELLED"),
                                                             run_("Review PR", conclusion="SKIPPED"), run_("Review PR")])]},
     FAST + ["12"], 0, ["#12 GREEN (approved)"]),
    ("an overall failure from a superseded cancelled run waits for the rest",
     {"12": [pr(rollup="FAILURE", checks=[run_("lint", "IN_PROGRESS", None), run_("Review PR", conclusion="CANCELLED"),
                                          run_("Review PR")])]},
     ["--interval", "0", "--max", "0", "12"], 3, ["TIMEOUT after 0 min; still waiting: #12 (checks 2/3 done)"]),
    ("an event survives a failure on another PR", {"12": [pr(state="MERGED")], "13": ["error"]}, FAST + ["12", "13"], 0, ["#12 MERGED"]),
]


def main():
    failures = []
    with tempfile.TemporaryDirectory() as root:
        bindir = os.path.join(root, "bin")
        os.makedirs(bindir)
        fake = os.path.join(bindir, "gh")
        with open(fake, "w") as f:
            f.write(FAKE_GH)
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
        for name, script, args, want_code, want_lines in CASES:
            with tempfile.TemporaryDirectory(dir=root) as case:
                path = os.path.join(case, "script.json")
                with open(path, "w") as f:
                    json.dump(script, f)
                env = {"PATH": bindir + os.pathsep + os.environ["PATH"], "FAKE_GH_SCRIPT": path,
                       "FAKE_GH_DIR": case, "HOME": case}
                done = subprocess.run(["bash", SCRIPT, *args], capture_output=True, text=True, env=env, timeout=30)
                lines = done.stdout.strip().splitlines()
                if done.returncode != want_code:
                    failures.append(f"{name}: exit {done.returncode}, expected {want_code}; out={lines} err={done.stderr.strip()[-200:]}")
                elif want_lines is not None and lines != want_lines:
                    failures.append(f"{name}: printed {lines}, expected {want_lines}")
        for rate, slow in ((4000, False), (100, True), (0, True)):
            with tempfile.TemporaryDirectory(dir=root) as case:
                path = os.path.join(case, "script.json")
                with open(path, "w") as f:
                    json.dump({"12": [dict(PENDING, _rate=rate), pr(state="MERGED")]}, f)
                env = {"PATH": bindir + os.pathsep + os.environ["PATH"], "FAKE_GH_SCRIPT": path,
                       "FAKE_GH_DIR": case, "HOME": case}
                began = time.monotonic()
                done = subprocess.run(["bash", SCRIPT, "--interval", "0.5", "12"], capture_output=True, text=True,
                                      env=env, timeout=30)
                elapsed = time.monotonic() - began
                if done.stdout.strip() != "#12 MERGED" or (elapsed >= 2.0) != slow:
                    failures.append(f"quota {rate} left: took {elapsed:.1f}s, expected {'at least' if slow else 'under'} 2s; out={done.stdout.strip()!r}")
        with tempfile.TemporaryDirectory(dir=root) as case:
            path = os.path.join(case, "script.json")
            with open(path, "w") as f:
                json.dump({"12": [dict(PENDING, _rate=100)]}, f)
            env = {"PATH": bindir + os.pathsep + os.environ["PATH"], "FAKE_GH_SCRIPT": path,
                   "FAKE_GH_DIR": case, "HOME": case}
            began = time.monotonic()
            done = subprocess.run(["bash", SCRIPT, "--interval", "1", "--max", "0.03", "12"], capture_output=True,
                                  text=True, env=env, timeout=30)
            elapsed = time.monotonic() - began
            if done.returncode != 3 or elapsed >= 5:
                failures.append(f"low quota past --max: exit {done.returncode} after {elapsed:.1f}s, expected 3 before 5s")
    for failure in failures:
        print(failure)
    print(f"{len(CASES) + 4} cases, {len(failures)} failures")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
