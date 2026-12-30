import http.server
import json
import os
import subprocess
import tempfile
import threading

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bin", "doctrine-external")
KEY = "sk-or-test-secret-123"
REVIEW = "**Verdict**: With fixes — negative count accepted.\n\n- Important: src/a.go:12 ..."


class Fake(http.server.BaseHTTPRequestHandler):
    script = []
    seen = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Fake.seen.append({"auth": self.headers.get("Authorization"), "body": body})
        status, payload = Fake.script.pop(0) if Fake.script else (200, ok())
        if status == "hang":
            threading.Event().wait(3)
            return
        raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path.endswith("/models/google/gemini-4-neon:free/endpoints") or "/models/openrouter/auto/" in self.path:
            status, raw = 200, json.dumps({"data": {"endpoints": []}}).encode()
        elif "/models/google/gemini-4-neon/endpoints" in self.path:
            status, raw = 200, json.dumps({"data": {"endpoints": [{"context_length": 2097152, "pricing": {"prompt": "0.0000054", "completion": "0.000027", "input_cache_read": "0.00000027"}},
                                                                  {"context_length": 1048576, "pricing": {"prompt": "0.0000015", "completion": "0.0000075"}},
                                                                  {"context_length": 1048576}]}}).encode()
        else:
            status, raw = 404, b'{"error": "no such model"}'
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format, *args):
        return


def ok(content=REVIEW, cost=0.0123, finish="stop"):
    return {"choices": [{"message": {"content": content}, "finish_reason": finish}],
            "usage": {"prompt_tokens": 1000, "completion_tokens": 200, "cost": cost}}


def run(root, port, args, key=KEY, script=(), extra_env=None, cwd=None):
    Fake.script, Fake.seen = list(script), []
    env = {"PATH": os.environ["PATH"], "HOME": root, "DOCTRINE_REVIEW_BACKOFF": "0",
           "DOCTRINE_OPENROUTER_URL": f"http://127.0.0.1:{port}/api/v1/chat/completions",
           "DOCTRINE_OPENAI_URL": f"http://127.0.0.1:{port}/v1/chat/completions",
           "DOCTRINE_OPENROUTER_BASE": f"http://127.0.0.1:{port}/api/v1",
           "DOCTRINE_CODEX": os.path.join(root, "fake-codex"), "OPENAI_API_KEY": KEY,
           "DOCTRINE_SECURITY": os.path.join(root, "fake-security"),
           "DOCTRINE_METRICS_DIR": os.path.join(root, "metrics")}
    env.update(extra_env or {})
    if key:
        env["OPENROUTER_API_KEY"] = key
    return subprocess.run(["bash", SCRIPT] + args, capture_output=True, text=True, env=env, timeout=30, cwd=cwd)


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    failures = []
    with tempfile.TemporaryDirectory() as root:
        with open(os.path.join(root, "fake-security"), "w") as f:
            f.write('#!/bin/bash\n[ -n "$FAKE_KEYCHAIN" ] && [ "$3" = "delivery-doctrine" ] && [ "$5" = "OPENROUTER_API_KEY" ]'
                    ' && { printf "%s\\n" "$FAKE_KEYCHAIN"; exit 0; }\nexit 44\n')
        os.chmod(os.path.join(root, "fake-security"), 0o755)
        files = {}
        for name, text in {"package": "# Review package\n## Diff\n+func Reserve(n int)",
                           "slice": "# S3 Reserve\nReject negative counts.",
                           "report": "DONE: tests green", "profile": "# go-style\nwrap errors"}.items():
            files[name] = os.path.join(root, name + ".md")
            with open(files[name], "w") as f:
                f.write(text)
        base = ["review", files["package"], "--model", "openrouter/google/gemini-4-neon", "--slice", files["slice"]]

        counted = []

        def case(name, args, want_code, want_out=(), want_err=(), key=KEY, script=(), check=None,
                 extra_env=None, cwd=None):
            counted.append(name)
            done = run(root, port, args, key=key, script=script, extra_env=extra_env, cwd=cwd)
            problems = []
            if done.returncode != want_code:
                problems.append(f"exit {done.returncode}, want {want_code}")
            for text in want_out:
                if text not in done.stdout:
                    problems.append(f"stdout lacks {text!r}")
            for text in want_err:
                if text not in done.stderr:
                    problems.append(f"stderr lacks {text!r}")
            if KEY in done.stdout + done.stderr:
                problems.append("the key was printed")
            if check:
                problems += check()
            if problems:
                failures.append(f"{name}: {'; '.join(problems)}\n  out={done.stdout[-300:]!r}\n  err={done.stderr[-300:]!r}")

        def request_shape():
            if not Fake.seen:
                return ["no request"]
            req = Fake.seen[0]
            body = req["body"]
            system, user = body["messages"][0]["content"], body["messages"][1]["content"]
            problems = []
            if req["auth"] != f"Bearer {KEY}":
                problems.append("no bearer key")
            if body["model"] != "google/gemini-4-neon":
                problems.append(f"model {body['model']}")
            if body.get("transforms") != [] or body.get("usage") != {"include": True}:
                problems.append("transforms or usage missing")
            if "## Stage 1" not in system or "second reviewer" not in system or "name: critic" in system:
                problems.append("system prompt is not the critic body plus preamble")
            for text in ("Reject negative counts", "DONE: tests green", "wrap errors", "+func Reserve", "test-first",
                         "Profile: ddd-hexagonal-reviewer"):
                if text not in user:
                    problems.append(f"user message lacks {text!r}")
            return problems

        full = base + ["--report", files["report"], "--profile", files["profile"]]
        case("review printed with usage", full, 0, [REVIEW, "1000 in, 200 out, $0.0123"], check=request_shape)
        out = os.path.join(root, "out.md")
        case("--out writes the review", base + ["--out", out], 0, [REVIEW],
             check=lambda: [] if REVIEW in open(out).read() else ["out file lacks review"])
        case("no key: skipped before any request", base, 3, [], ["OPENROUTER_API_KEY is not set"], key="",
             check=lambda: ["a request was sent"] if Fake.seen else [])
        case("bad model id", ["review", files["package"], "--model", "gem ini;rm", "--slice", files["slice"]], 2, [], ["bad model id"])
        case("missing slice file", ["review", files["package"], "--model", "openrouter/x/y", "--slice", os.path.join(root, "nope")], 2, [],
             ["cannot read slice file"])
        case("401 fails at once, key hidden", base, 4, [], ["HTTP 401"],
             script=[(401, {"error": {"message": f"bad key {KEY}"}})],
             check=lambda: [] if len(Fake.seen) == 1 else [f"{len(Fake.seen)} requests"])
        case("429 then success retries", base, 0, [REVIEW], script=[(429, {"error": "slow down"}), (200, ok())],
             check=lambda: [] if len(Fake.seen) == 2 else [f"{len(Fake.seen)} requests"])
        case("503 three times gives up", base, 4, [], ["HTTP 503"], script=[(503, {})] * 3)
        case("empty content", base, 6, [], ["empty answer"], script=[(200, ok(content=""))])
        case("not JSON", base, 6, [], ["not JSON"], script=[(200, b"<html>gateway</html>")])
        case("timeout", base + ["--timeout", "1"], 5, [], ["no answer within 1 s"], script=[("hang", None)])
        case("profile by skill name", base + ["--profile", "delivery-doctrine:go-style"], 0, [REVIEW],
             check=lambda: [] if "Profile: delivery-doctrine:go-style" in Fake.seen[0]["body"]["messages"][1]["content"]
             else ["go-style not included"])
        case("unknown skill name", base + ["--profile", "no-such-skill"], 2, [], ["cannot read profile"])
        case("no cost field still prints tokens", base, 0, ["1000 in, 200 out,"],
             script=[(200, {"choices": [{"message": {"content": REVIEW}}], "usage": {"prompt_tokens": 1000, "completion_tokens": 200}})])
        nothing_sent = lambda: ["a request was sent"] if Fake.seen else []
        case("--out into a missing directory fails before the call", base + ["--out", os.path.join(root, "no/such/x.md")],
             2, [], ["--out directory does not exist"], check=nothing_sent)
        case("output cut at the limit is marked", base, 0, [REVIEW, "TRUNCATED"], script=[(200, ok(finish="length"))])
        long_key = "x" * 285 + KEY
        case("key straddling the error cut stays hidden", base, 4, [], ["HTTP 401"],
             script=[(401, {"error": long_key})])
        case("over --max-bytes refused before the call", base + ["--max-bytes", "100"], 2, [], ["over --max-bytes"],
             check=nothing_sent)
        case("connection refused retries then exits 4", base, 4, [], ["cannot reach openrouter"],
             extra_env={"DOCTRINE_OPENROUTER_URL": "http://127.0.0.1:1/x"})
        case("single-segment model id accepted", ["review", files["package"], "--model", "openrouter/auto", "--slice", files["slice"]],
             0, [REVIEW], check=lambda: [] if Fake.seen and Fake.seen[0]["body"]["model"] == "auto" else ["model not auto"])
        case("timeout 0 refused", base + ["--timeout", "0"], 2, [], ["must be above 0"], check=nothing_sent)
        case("missing report file", base + ["--report", os.path.join(root, "nope.md")], 2, [], ["cannot read report"])
        case(".md profile in the working directory is a path", base + ["--profile", "profile.md"], 0, [REVIEW], cwd=root,
             check=lambda: [] if "wrap errors" in Fake.seen[0]["body"]["messages"][1]["content"] else ["profile.md not read"])
        plugin = os.path.join(os.path.dirname(SCRIPT), "..")
        case("CLAUDE_PLUGIN_ROOT is honoured", base, 0, [REVIEW], extra_env={"CLAUDE_PLUGIN_ROOT": plugin})
        case("CLAUDE_PLUGIN_ROOT wrong fails clearly", base, 2, [], ["cannot read"],
             extra_env={"CLAUDE_PLUGIN_ROOT": os.path.join(root, "nowhere")})
        fake_codex = os.path.join(root, "fake-codex")
        with open(fake_codex, "w") as f:
            f.write("""#!/bin/bash
args="$*"; out=""
while [ $# -gt 0 ]; do [ "$1" = "-o" ] && out="$2"; shift; done
printf '%s\n' "$args" > "$CODEX_ARGS"; cat > "$CODEX_STDIN"; env | grep -c "^OPENAI_API_KEY=\\|^OPENROUTER_API_KEY=" > "$CODEX_ARGS.keys" || true; env > "$CODEX_ARGS.env"
case "${CODEX_MODE:-ok}" in
  ok) printf '%s' "codex says: With fixes" > "$out"
      printf '%s\n' '{"type":"thread.started"}' '{"type":"turn.completed","usage":{"input_tokens":17218,"cached_input_tokens":6431,"output_tokens":146}}' ;;
  fail) echo "not logged in" >&2; exit 1 ;;
  leak) printf 'key is %s' "$OPENROUTER_API_KEY" > "$out" ;;
  leakfail) echo "auth failed for $OPENROUTER_API_KEY" >&2; exit 1 ;;
  hang) sleep 5 ;;
  empty) : ;;
esac
""")
        os.chmod(fake_codex, 0o755)
        cargs, cstdin = os.path.join(root, "codex-args"), os.path.join(root, "codex-stdin")
        cenv = {"CODEX_ARGS": cargs, "CODEX_STDIN": cstdin, "DOCTRINE_CODEX_ENV": "CODEX_ARGS,CODEX_STDIN,CODEX_MODE"}
        cbase = ["review", files["package"], "--model", "codex/gpt-6.3-astra", "--slice", files["slice"], "--dir", root]

        def codex_shape():
            args, stdin = open(cargs).read(), open(cstdin).read()
            problems = [] if '-m gpt-6.3-astra -c model_reasoning_effort="medium" -s read-only -C ' + root in args and "--ephemeral" in args and "--ignore-user-config" in args else [f"args {args!r}"]
            if "read-only sandbox, working in " + root not in stdin or "+func Reserve" not in stdin or "## Stage 1" not in stdin:
                problems.append("codex prompt lacks sandbox note, package or critic body")
            if open(cargs + ".keys").read().strip() != "0":
                problems.append("codex saw an API key in its environment")
            if "-c features.apps=false" not in args:
                problems.append("the apps of the ChatGPT login are not turned off")
            return problems + (["an HTTP request was sent"] if Fake.seen else [])
        case("codex review, no key needed", cbase, 0, ["codex says: With fixes", "Codex login, 17,218 in (6,431 cached), 146 out"], key="",
             extra_env=cenv, check=codex_shape)
        case("codex failure exits 4", cbase, 4, [], ["codex exited 1", "not logged in"], extra_env=dict(cenv, CODEX_MODE="fail"))
        case("codex timeout exits 5", cbase + ["--timeout", "1"], 5, [], ["no answer within 1 s"], extra_env=dict(cenv, CODEX_MODE="hang"))
        case("codex empty answer exits 6", cbase, 6, [], ["empty answer"], extra_env=dict(cenv, CODEX_MODE="empty"))
        case("codex missing exits 3", cbase, 3, [], ["codex is not installed"],
             extra_env=dict(cenv, DOCTRINE_CODEX=os.path.join(root, "no-codex")))
        case("codex id with a vendor is refused", ["review", files["package"], "--model", "codex/openai/x", "--slice", files["slice"]],
             2, [], ["bad model id"])

        def openai_shape():
            body = Fake.seen[0]["body"] if Fake.seen else {}
            return [] if body.get("model") == "gpt-6.3-astra" and "transforms" not in body and "usage" not in body \
                else [f"openai body {str(body)[:120]}"]
        obase = ["review", files["package"], "--model", "openai/gpt-6.3-astra", "--slice", files["slice"]]
        case("openai provider goes direct", obase, 0, [REVIEW, "1000 in, 200 out"], key="", check=openai_shape)
        case("openai without its key exits 3", obase, 3, [], ["OPENAI_API_KEY is not set"], key="",
             extra_env={"OPENAI_API_KEY": ""})

        question = os.path.join(root, "q.md")
        with open(question, "w") as f:
            f.write("Why do fraud holds move to claims?")
        ctx = os.path.join(root, "research.md")
        with open(ctx, "w") as f:
            f.write("- holds.go:40 moves the hold (source: services/holds.go:40)")

        def ask_shape():
            body = Fake.seen[0]["body"]
            system, user = body["messages"][0]["content"], body["messages"][1]["content"]
            problems = [] if "**NEED**" in system and "## Stage 1" not in system else ["ask system prompt wrong"]
            for text in ("Why do fraud holds move to claims?", "holds.go:40", "Context: research.md"):
                if text not in user:
                    problems.append(f"ask user message lacks {text!r}")
            return problems
        case("ask with @question and context", ["ask", "--model", "openrouter/google/gemini-4-neon", "--question", "@" + question,
             "--context", ctx], 0, [REVIEW, "[ask by openrouter/google/gemini-4-neon"], check=ask_shape)
        case("ask with a missing context file", ["ask", "--model", "openrouter/x/y", "--question", "q", "--context",
             os.path.join(root, "none.md")], 2, [], ["cannot read context"])
        case("codex ask passes --dir to -C", ["ask", "--model", "codex/gpt-6.3-astra", "--question", "q", "--context", ctx,
             "--dir", root], 0, ["codex says"], extra_env=cenv,
             check=lambda: [] if "-C " + root in open(cargs).read() and "**NEED**" in open(cstdin).read() else ["ask via codex wrong"])
        case("--dir must be a directory", base + ["--dir", os.path.join(root, "nope")], 2, [], ["--dir is not a directory"])
        case("ask with a profile", ["ask", "--model", "openrouter/x/y", "--question", "q", "--context", ctx, "--profile",
             files["profile"]], 0, [REVIEW], check=lambda: [] if "wrap errors" in Fake.seen[0]["body"]["messages"][1]["content"]
             else ["profile missing"])
        case("200 with an error body exits 4", base, 4, [], ["openrouter error"],
             script=[(200, {"error": {"message": "no provider", "code": 404}})])
        chome = os.path.join(root, "codex-home")
        os.makedirs(chome, exist_ok=True)
        with open(os.path.join(chome, "config.toml"), "w") as f:
            f.write('[mcp_servers.docs-mcp]\nurl = "https://mcp.example.com/mcp"\nenabled = true\n'
                    'bearer_token_env_var = "DOCS_API_KEY"\nhttp_headers = { "X-Team" = "ops 😀" }\n'
                    '[mcp_servers.other]\ncommand = "x"\nenv = { SECRET = "s" }\n'
                    '[mcp_servers.stdio]\ncommand = "srv"\nargs = ["--x"]\nenabled_tools = ["read"]\n'
                    'env = { STDIO_TOKEN = "tok-123" }\n'
                    '[mcp_servers.broken]\nenabled = true\n'
                    '[mcp_servers.off]\nurl = "https://x"\nenabled = false\nenabled_tools = ["a"]\n')
        menv = dict(cenv, CODEX_HOME=chome, DOCS_API_KEY="docs-key-1", UNRELATED_SECRET="nope-42")
        mask = ["ask", "--model", "codex/gpt-6.3-astra", "--question", "q", "--dir", root]

        def mcp_shape():
            args, stdin = open(cargs).read(), open(cstdin).read()
            problems = []
            for want in ('mcp_servers.docs-mcp.url="https://mcp.example.com/mcp"',
                         'mcp_servers.docs-mcp.enabled_tools=["search", "fetch"]', "--ignore-user-config",
                         "-c mcp_servers.docs-mcp.required=true", "-c features.apps=false"):
                if want not in args:
                    problems.append(f"args lack {want}")
            if "other" in args or "SECRET" in args or "enabled=" in args.replace("enabled_tools", ""):
                problems.append("an unnamed server, its env or `enabled` leaked into the args")
            if 'mcp_servers.docs-mcp.http_headers={"X-Team" = "ops 😀"}' not in args:
                problems.append("table or non-ASCII value not encoded as TOML")
            env = open(cenv_dump).read()
            if "DOCS_API_KEY=docs-key-1" not in env:
                problems.append("the server's bearer token variable was stripped")
            if "nope-42" in env:
                problems.append("an unrelated variable reached codex")
            if 'shell_environment_policy.inherit="core"' not in args:
                problems.append("codex shell not limited to the core environment")
            if "MCP tools offered (docs-mcp)" not in stdin or "Gather the facts you need yourself" not in stdin:
                problems.append("prompt lacks the MCP note")
            return problems
        cenv_dump = cargs + ".env"
        case("--mcp loads only the named server with its tools", mask + ["--mcp", "docs-mcp:search,fetch"], 0,
             ["codex says"], extra_env=menv, check=mcp_shape)
        case("--mcp with an unknown server", mask + ["--mcp", "nope"], 2, [], ["no MCP server 'nope'"], extra_env=menv)
        case("--mcp needs codex", ["ask", "--model", "openrouter/x/y", "--question", "q", "--mcp", "docs-mcp"], 2, [],
             ["--mcp needs a codex/ model"], extra_env=menv)
        def stdio_shape():
            args, env = open(cargs).read(), open(cenv_dump).read()
            problems = [] if 'mcp_servers.stdio.enabled_tools=["read"]' in args else ["user's enabled_tools not carried"]
            if "tok-123" in args or 'mcp_servers.stdio.env_vars=["STDIO_TOKEN"]' not in args:
                problems.append("env value on the command line or its name missing from env_vars")
            if "STDIO_TOKEN=tok-123" not in env:
                problems.append("env value not passed to codex")
            return problems
        case("--mcp stdio server: user's tools kept, env by name only", mask + ["--mcp", "stdio"], 0, ["codex says"],
             extra_env=menv, check=stdio_shape)
        case("--mcp server with neither url nor command", mask + ["--mcp", "broken"], 2, [], ["neither url nor command"],
             extra_env=menv)
        case("--mcp without any tool list is refused", mask + ["--mcp", "docs-mcp"], 2, [], ["needs a tool list"],
             extra_env=menv)
        case("--mcp disabled server is refused", mask + ["--mcp", "off"], 2, [], ["is disabled"], extra_env=menv)
        case("--mcp bad name", mask + ["--mcp", "a b"], 2, [], ["bad MCP server name"], extra_env=menv)
        case("--mcp without a codex config", mask + ["--mcp", "docs-mcp"], 2, [], ["cannot read the MCP servers"],
             extra_env=dict(cenv, CODEX_HOME=os.path.join(root, "no-home")))
        case("codex @high effort", ["review", files["package"], "--model", "codex/gpt-6.3-astra@high", "--slice",
             files["slice"], "--dir", root], 0, ["codex/gpt-6.3-astra@high"], extra_env=cenv,
             check=lambda: [] if 'model_reasoning_effort="high"' in open(cargs).read() else ["effort not passed"])
        case("openrouter @low effort", base[:3] + ["openrouter/google/gemini-4-neon@low"] + base[4:], 0, [REVIEW],
             check=lambda: [] if Fake.seen and Fake.seen[0]["body"].get("reasoning") == {"effort": "low"} else ["no reasoning"])
        case("openai @medium effort", ["review", files["package"], "--model", "openai/gpt-6.3-astra@medium", "--slice",
             files["slice"]], 0, [REVIEW],
             check=lambda: [] if Fake.seen and Fake.seen[0]["body"].get("reasoning_effort") == "medium" else ["no effort"])
        case("openrouter without effort sends none", base, 0, [REVIEW],
             check=lambda: ["reasoning sent"] if "reasoning" in Fake.seen[0]["body"] else [])
        case("bad effort", base[:3] + ["codex/x@turbo"] + base[4:], 2, [], ["bad reasoning effort"])
        case("odd effort text still names the effort", base[:3] + ["codex/x@x-high"] + base[4:], 2, [], ["bad reasoning effort"])
        spec = os.path.join(root, "spec")
        os.makedirs(os.path.join(spec, "slices"))
        for name, text in {"plan.md": "Status: planned\nRefunds over 100 need approval.",
                           "slices.md": "Base: in place @ abc123\nWave 1: S0. Wave 2: S2, S10.",
                           "slices/0-skeleton.md": "# S0 skeleton", "slices/10-audit.md": "# S10 audit",
                           "slices/2-approve.md": "# S2 approve"}.items():
            with open(os.path.join(spec, name), "w") as f:
                f.write(text)
        problem = os.path.join(root, "problem.md")
        with open(problem, "w") as f:
            f.write("Ticket: approvals for large refunds")
        pbase = ["plan", spec, "--model", "openrouter/google/gemini-4-neon", "--problem", problem]

        def plan_shape():
            body = Fake.seen[0]["body"] if Fake.seen else {"messages": [{"content": ""}, {"content": ""}]}
            system, user = body["messages"][0]["content"], body["messages"][1]["content"]
            problems = [] if "second plan-critic" in system and "## Check" in system and "name: plan-critic" not in system \
                else ["plan system prompt is not the plan-critic body plus preamble"]
            for text in ("Problem statement as given", "Ticket: approvals", "Spec: plan.md", "Refunds over 100",
                         "Wave plan: slices.md", "Profile: thin-slice-planner"):
                if text not in user:
                    problems.append(f"plan user message lacks {text!r}")
            if "Spec: design.md" in user:
                problems.append("a missing spec doc was named")
            if not user.find("# S0 skeleton") < user.find("# S2 approve") < user.find("# S10 audit"):
                problems.append("slice files not in slice order")
            return problems
        case("plan review of a spec folder", pbase, 0,
             [REVIEW, "[plan by openrouter/google/gemini-4-neon"], check=plan_shape)
        case("plan without slices.md", ["plan", os.path.join(spec, "slices"), "--model", "openrouter/x/y", "--problem", problem],
             2, [], ["cannot read wave plan"], check=nothing_sent)
        case("plan spec must be a folder", ["plan", problem, "--model", "openrouter/x/y", "--problem", problem], 2, [],
             ["spec folder is not a directory"], check=nothing_sent)
        case("plan needs the problem statement", ["plan", spec, "--model", "openrouter/x/y"], 2, [], ["--problem"],
             check=nothing_sent)
        bare = os.path.join(root, "bare-spec")
        os.makedirs(os.path.join(bare, "slices"))
        with open(os.path.join(bare, "slices.md"), "w") as f:
            f.write("Wave 1: S0")
        case("plan without slice files", ["plan", bare, "--model", "openrouter/x/y", "--problem", problem], 2, [],
             ["no slice files in"], check=nothing_sent)
        case("codex plan reads the base", ["plan", spec, "--model", "codex/gpt-6.3-astra", "--problem", problem, "--dir", root], 0,
             ["codex says", "[plan by codex/gpt-6.3-astra@medium"], extra_env=cenv,
             check=lambda: [] if "-C " + root in open(cargs).read() and "second plan-critic" in open(cstdin).read()
             and "# S10 audit" in open(cstdin).read() else ["codex plan prompt or -C wrong"])
        vbase = ["plan", spec, "--model", "codex/openrouter/google/gemini-4-neon", "--problem", problem, "--dir", root]

        def via_shape():
            args, problems = open(cargs).read(), []
            for want in ('model_provider="openrouter"', "-m google/gemini-4-neon ", 'wire_api="responses"',
                         f'base_url="http://127.0.0.1:{port}/api/v1"', "model_context_window=1048576",
                         'model_reasoning_effort="medium"', "-C " + root, "--ignore-user-config"):
                if want not in args:
                    problems.append(f"args lack {want!r}")
            if open(cargs + ".keys").read().strip() != "1" or KEY not in open(cargs + ".env").read():
                problems.append("codex did not get the OpenRouter key")
            if "OPENAI_API_KEY" in open(cargs + ".env").read():
                problems.append("another key reached codex")
            return problems + (["a chat request was sent"] if Fake.seen else [])
        case("codex/openrouter runs the model inside codex", vbase, 0,
             ["codex says", "[plan by codex/openrouter/google/gemini-4-neon@medium: OpenRouter key via Codex, 17,218 in (6,431 cached), 146 out, about $0.06 at list price"],
             extra_env=cenv, check=via_shape)
        case("codex/openrouter without the key exits 3", vbase, 3, [], ["OPENROUTER_API_KEY is not set"], key="",
             extra_env=cenv)
        case("codex/openrouter with an unknown context window exits 4", ["plan", spec, "--model", "codex/openrouter/x/y",
             "--problem", problem, "--dir", root], 4, [], ["cannot read the context window"], extra_env=cenv)
        case("a key in codex's answer is masked", vbase, 0, ["key is ***"], extra_env=dict(cenv, CODEX_MODE="leak"))
        case("a key in codex's error is masked", vbase, 4, [], ["auth failed for ***"],
             extra_env=dict(cenv, CODEX_MODE="leakfail"))
        case("plan --mcp loads the named server", vbase + ["--mcp", "docs-mcp:search,fetch"], 0, ["codex says"],
             extra_env=menv, check=lambda: [] if 'mcp_servers.docs-mcp.enabled_tools=["search", "fetch"]' in open(cargs).read()
             and "MCP tools offered (docs-mcp)" in open(cstdin).read() else ["plan --mcp not passed"])
        case("openrouter's own router ids are plain openrouter ids", ["plan", spec, "--model", "openrouter/openrouter/auto",
             "--problem", problem], 0, [REVIEW],
             check=lambda: [] if Fake.seen and Fake.seen[0]["body"]["model"] == "openrouter/auto" else ["model not openrouter/auto"])
        case("three-segment openrouter id is refused", ["plan", spec, "--model", "openrouter/openrouter/x/y", "--problem", problem],
             2, [], ["bad model id"])
        case("codex/openrouter needs a vendor", ["plan", spec, "--model", "codex/openrouter/gemini", "--problem", problem],
             2, [], ["bad model id"])
        case("a :variant falls back to its base model's window", ["plan", spec, "--model",
             "codex/openrouter/google/gemini-4-neon:free", "--problem", problem, "--dir", root], 0, ["codex says"],
             extra_env=cenv, check=lambda: [] if "model_context_window=1048576" in open(cargs).read() else ["no fallback window"])
        case("a router id via codex names the cause", ["plan", spec, "--model", "codex/openrouter/openrouter/auto",
             "--problem", problem, "--dir", root], 4, [], ["lists no endpoints"], extra_env=cenv)
        case("review takes no --mcp", base + ["--mcp", "docs-mcp:search"], 2, [], ["unrecognized arguments"])
        bearer = lambda: [] if Fake.seen and Fake.seen[0]["auth"] == f"Bearer {KEY}" else ["key not used"]
        case("a key missing from the environment comes from the Keychain", base, 0, [REVIEW], key="",
             extra_env={"FAKE_KEYCHAIN": KEY}, check=bearer)
        kdir = os.path.join(root, ".config", "delivery-doctrine")
        os.makedirs(kdir, exist_ok=True)
        kfile = os.path.join(kdir, "keys")
        with open(kfile, "w") as f:
            f.write(f"# keys\nOTHER=x\nexport OPENROUTER_API_KEY='{KEY}'\n")
        os.chmod(kfile, 0o600)
        case("then from the owner-only keys file", base, 0, [REVIEW], key="", check=bearer)
        os.chmod(kfile, 0o644)
        case("a keys file others can read is refused", base, 3, [], ["readable by others"], key="", check=nothing_sent)
        os.remove(kfile)
        case("the environment wins over the Keychain", base, 0, [REVIEW], extra_env={"FAKE_KEYCHAIN": "sk-other"},
             check=bearer)
        case("codex/openrouter gets a Keychain key", vbase, 0, ["codex says"], key="",
             extra_env=dict(cenv, FAKE_KEYCHAIN=KEY),
             check=lambda: [] if KEY in open(cargs + ".env").read() else ["codex did not get the Keychain key"])
        with open(kfile, "w") as f:
            f.write(f"OPENROUTER_API_KEY={KEY}  # personal\n")
        os.chmod(kfile, 0o600)
        case("an inline comment in the keys file is not part of the key", base, 0, [REVIEW], key="", check=bearer)
        os.remove(kfile)
        log = os.path.join(root, "metrics", "external.jsonl")

        def last_logged():
            with open(log) as f:
                return json.loads(f.read().splitlines()[-1])
        case("a run is logged with its cost", base, 0, [REVIEW],
             check=lambda: [] if (r := last_logged())["exit"] == 0 and r["cost_usd"] == 0.0123 and r["model"] ==
             "openrouter/google/gemini-4-neon" and r["mode"] == "review" else [f"logged {last_logged()}"])
        case("a codex/openrouter run logs an estimate", vbase, 0, ["codex says"], extra_env=cenv,
             check=lambda: [] if (r := last_logged())["cost_estimated"] and r["cost_usd"] == 0.0639 and r["cached"] == 6431
             else [f"logged {last_logged()}"])
        case("a failed run is logged with its exit", base, 4, [], ["HTTP 503"], script=[(503, {})] * 3,
             check=lambda: [] if last_logged()["exit"] == 4 else [f"logged {last_logged()}"])
        case("logging can be turned off", base, 0, [REVIEW], extra_env={"DOCTRINE_METRICS_DIR": "off"},
             check=lambda: [] if last_logged()["exit"] == 4 else ["logged while off"])
        cases = len(counted)
    server.shutdown()
    for failure in failures:
        print(failure)
    print(f"{cases} cases, {len(failures)} failures")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
