import json
import os
import subprocess
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SCRIPT = os.path.join(ROOT, "hooks", "inject-doctrine.sh")
LIMIT = 9000


def run(home, part, cwd=None, limit=None):
    env = {"PATH": os.environ["PATH"], "HOME": home, "CLAUDE_PLUGIN_ROOT": ROOT}
    if limit:
        env["DOCTRINE_HOOK_LIMIT"] = str(limit)
    done = subprocess.run(["bash", SCRIPT] + part.split(), input=json.dumps({"cwd": cwd or home}),
                          capture_output=True, text=True, env=env, timeout=30)
    return done.returncode, done.stdout


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                   env={"PATH": os.environ["PATH"], "HOME": cwd, "GIT_CONFIG_NOSYSTEM": "1"})


def main():
    failures, count = [], 0

    def check(name, ok, detail=""):
        nonlocal count
        count += 1
        if not ok:
            failures.append(f"{name}: {detail}")

    with tempfile.TemporaryDirectory() as home:
        doctrine = open(os.path.join(ROOT, "doctrine", "DOCTRINE.md"), encoding="utf-8").read()
        _, one = run(home, "doctrine 1")
        _, two = run(home, "doctrine 2")
        for name, out in (("part 1", one), ("part 2", two)):
            check(f"doctrine {name} under the hook cap", len(out.encode()) <= LIMIT, f"{len(out.encode())} bytes")
        body = one.split("\n[The doctrine continues")[0] + two.split("(continued)\n\n", 1)[1]
        check("the two parts hold the whole doctrine", body == doctrine)
        check("part 2 says what it is", two.startswith("# Delivery Doctrine, part 2 of 2"))

        _, out = run(home, "personal")
        check("no personal profile, no output", out == "", repr(out[:80]))
        os.makedirs(os.path.join(home, ".claude"))
        personal = os.path.join(home, ".claude", "delivery-doctrine.md")
        with open(personal, "w") as f:
            f.write("## Models\n- critic: fable\n")
        _, out = run(home, "personal")
        check("small personal profile shown whole", "- critic: fable" in out and "Personal profile" in out)
        with open(personal, "w") as f:
            f.write("".join(f"line {i} of a long profile, written to pass the hook cap\n" for i in range(1, 501)))
        _, out = run(home, "personal")
        check("long profile kept under the cap", len(out.encode()) <= LIMIT, f"{len(out.encode())} bytes")
        shown = [l for l in out.splitlines() if l.startswith("line ")]
        want = f"Read {personal} from line {len(shown) + 1} before acting on it"
        check("long profile says where to read on", want in out and shown[-1] == f"line {len(shown)} of a long profile, written to pass the hook cap",
              out[-200:])

        with open(personal, "w") as f:
            f.write("".join(f"línea {i} — ünïcödé ✓\n" for i in range(1, 301)) + "form\x0cfeed\nlast\n")
        _, out = run(home, "personal", limit=2000)
        check("multibyte profile counted in bytes", len(out.encode()) <= 2000, f"{len(out.encode())} bytes")
        shown = [l for l in out.splitlines() if l.startswith("línea ")]
        check("pointer counts lines as Read does", f"from line {len(shown) + 1} before" in out, out[-160:])

        repo = os.path.join(home, "repo")
        os.makedirs(os.path.join(repo, ".claude"))
        git("init", "-q", "-b", "main", cwd=repo)
        git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "x", cwd=repo)
        with open(os.path.join(repo, ".claude", "delivery-doctrine.md"), "w") as f:
            f.write("team rules\n")
        with open(os.path.join(repo, ".claude", "delivery-doctrine.local.md"), "w") as f:
            f.write("my local rules\n")
        _, out = run(home, "repo", cwd=repo)
        check("team profile", "team rules" in out and "wins over the personal profile" in out, repr(out[:120]))
        _, out = run(home, "local", cwd=repo)
        check("local profile", "my local rules" in out and "wins over every other profile" in out, repr(out[:120]))
        wt = os.path.join(home, "wt")
        git("worktree", "add", "-q", "--detach", wt, cwd=repo)
        _, out = run(home, "local", cwd=wt)
        check("a worktree falls back to the main checkout's local profile", "my local rules" in out, repr(out[:120]))
        os.remove(os.path.join(repo, ".claude", "delivery-doctrine.local.md"))
        secret = os.path.join(home, "secret.md")
        with open(secret, "w") as f:
            f.write("private\n")
        os.symlink(secret, os.path.join(repo, ".claude", "delivery-doctrine.local.md"))
        _, out = run(home, "local", cwd=repo)
        check("a symlinked repository profile is skipped", "private" not in out, repr(out[:120]))
        _, out = run(home, "repo", cwd=home)
        check("outside a repository, no repository profile", out == "", repr(out[:80]))

    hooks = json.load(open(os.path.join(ROOT, "hooks", "hooks.json")))["hooks"]["SessionStart"][0]["hooks"]
    parts = [h["command"].split("inject-doctrine.sh\" ")[-1] for h in hooks if "inject-doctrine" in h["command"]]
    check("hooks.json runs every part", parts == ["doctrine 1", "doctrine 2", "personal", "repo", "local"], str(parts))

    for failure in failures:
        print(failure)
    print(f"{count} checks, {len(failures)} failures")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
