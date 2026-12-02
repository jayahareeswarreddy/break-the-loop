"""Claude Code hook for break-the-loop. Never fails the tool call: always exits 0.

  session  - SessionStart: one-line reminder to use the skill
  post     - PostToolUse(Bash): if a test/build command fails with the same error signature
             again, tell the agent (2nd time: warning, 3rd time: STOP). A passing run resets.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "break-the-loop" / "scripts"))
from attempts import signature  # noqa: E402

TEST_CMD = re.compile(r"\b(pytest|unittest|tox|nox|jest|vitest|mocha|npm (run )?test|pnpm (run )?test|yarn test|"
                      r"go (test|build|vet)|cargo (test|build|check)|mvn|gradle|dotnet (test|build)|make|tsc|"
                      r"rspec|phpunit|ruff|mypy|eslint|npm run (build|lint|typecheck))\b")
FAILED = re.compile(r"\b(\d+ failed|FAILED|FAIL\b|Traceback|Error:|error\[|ERROR|failed with|panic:|"
                    r"AssertionError|Exception)", re.I)


def emit(event, text):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}))


def state_file(cwd):
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=cwd, capture_output=True,
                             text=True).stdout.strip()
    except OSError:
        top = ""
    d = Path(top or cwd) / ".attempts"
    d.mkdir(exist_ok=True)
    return d / "auto.json"


def post(data):
    cmd = (data.get("tool_input") or {}).get("command", "")
    if not TEST_CMD.search(cmd):
        return
    resp = data.get("tool_response") or {}
    out = resp if isinstance(resp, str) else "%s\n%s" % (resp.get("stdout", ""), resp.get("stderr", ""))
    path = state_file(data.get("cwd") or ".")
    counts = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if not FAILED.search(out):
        if counts:
            path.unlink()
        return
    sig = signature(out)
    counts[sig] = counts.get(sig, 0) + 1
    path.write_text(json.dumps(counts), encoding="utf-8")
    n = counts[sig]
    if n == 2:
        emit("PostToolUse", "break-the-loop: this is the 2nd time `%s` failed with the same error (%s). "
             "Your next fix must be a different kind of fix based on evidence - print the real values, read the "
             "code path - not a variation of the last one. Log it with attempts.py." % (cmd, sig))
    elif n >= 3:
        emit("PostToolUse", "break-the-loop: STOP. `%s` has failed %d times with the same error (%s). Do not try "
             "another variation. Use the break-the-loop skill's root-cause mode: reproduce minimally, print the "
             "actual values, read the code path, state the cause with evidence - or ask the user. Never weaken "
             "or skip the test to get past it." % (cmd, n, sig))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return 0
    try:
        if mode == "session":
            emit("SessionStart", "break-the-loop is installed: when fixing a failure, log each fix attempt with "
                 "the break-the-loop skill before making it, and follow its exit code.")
        elif mode == "post":
            post(data)
    except Exception:  # a broken hook must never break the user's session
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
