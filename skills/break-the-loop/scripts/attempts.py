#!/usr/bin/env python3
"""break-the-loop: stop retrying the same failing fix.

  attempts.py log --error "<error output>" --fix "<what you will change>"   (or --error-file F)
  attempts.py status
  attempts.py solved        # the problem is fixed: clear the log

`log` exit codes: 0 go ahead, 1 second attempt at the same error (must be a different
kind of fix), 2 STOP - switch to root-cause debugging or ask the user.
Python 3.8+, no dependencies.
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SAME_ERROR_STOP = 3   # 3rd attempt at the same error -> stop
TOTAL_STOP = 6        # 6 attempts in a row without "solved" -> stop (whack-a-mole)

_ERROR_LINE = re.compile(r"(error|exception|fail|panic|fatal|traceback|undefined|cannot|not found)", re.I)
_FRAME = re.compile(r"^\s*(file \"|at |traceback|\^+$|~+$)", re.I)
_PATH = re.compile(r"[a-z]:\\[^\s:'\"()]+|(?:\.{0,2}/)?(?:[\w.-]+/)+[\w.-]+", re.I)
_LOCATION = re.compile(r"\(?(?:[a-z]:)?[\w./\\-]*\.\w+:\d+(?::\d+)?\)?:?", re.I)
_HEX = re.compile(r"0x[0-9a-f]+", re.I)
_NUM = re.compile(r"\d+(?:[.:-]\d+)*")


def signature(text: str) -> str:
    """Normalise an error so 'the same failure' matches across attempts."""
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    if not lines:
        return "(empty)"
    chosen = next((ln for ln in reversed(lines) if _ERROR_LINE.search(ln) and not _FRAME.match(ln)),
                  lines[-1])
    s = chosen.lower()
    s = _LOCATION.sub(" ", s)  # "file.py:12:5" / "(file.py:8)" - where, not what
    s = _PATH.sub("<path>", s)
    s = _HEX.sub("<hex>", s)
    s = _NUM.sub("<n>", s)
    return re.sub(r"\s+", " ", s).strip()[:200]


def _git(cwd, *args):
    try:
        p = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)
        return p.stdout.strip() if p.returncode == 0 else None
    except FileNotFoundError:
        return None


def _root():
    top = _git(Path.cwd(), "rev-parse", "--show-toplevel")
    return Path(top) if top else Path.cwd()


def _log_path(root):
    path = root / ".attempts" / "log.json"
    if not path.parent.exists():
        path.parent.mkdir(parents=True)
        exclude = _git(root, "rev-parse", "--git-path", "info/exclude")
        if exclude:
            ex = root / exclude
            ex.parent.mkdir(parents=True, exist_ok=True)
            text = ex.read_text(encoding="utf-8") if ex.exists() else ""
            if ".attempts/" not in text.splitlines():
                ex.write_text(text + ("" if text.endswith("\n") or not text else "\n") + ".attempts/\n",
                              encoding="utf-8")
    return path


def _load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"attempts": []}


def _plural(n):
    return "%d attempt%s" % (n, "" if n == 1 else "s")


def cmd_log(args):
    error = Path(args.error_file).read_text(encoding="utf-8", errors="replace") if args.error_file else args.error
    sig = signature(error)
    path = _log_path(_root())
    data = _load(path)
    previous = [a for a in data["attempts"] if a["sig"] == sig]
    data["attempts"].append({"sig": sig, "fix": args.fix,
                             "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    n, total = len(previous) + 1, len(data["attempts"])
    tried = "".join("  %d. %s\n" % (i + 1, a["fix"]) for i, a in enumerate(previous))

    if n >= SAME_ERROR_STOP or total >= TOTAL_STOP:
        why = ("this is attempt %d at the same error" % n if n >= SAME_ERROR_STOP
               else "%d fix attempts in a row without solving the problem (each fix uncovers a new failure)" % total)
        print("STOP - %s.\nError: %s\nAlready tried:\n%s" % (why, sig, tried or "  (see `attempts.py status`)\n"))
        print("Do not make another variation of these fixes. Switch to root cause mode:\n"
              "  1. Reproduce the failure with the smallest command you can.\n"
              "  2. Print or log the actual values at the failing point; do not guess them.\n"
              "  3. Read the code path from the input to the failure.\n"
              "  4. State the root cause with the evidence, then make ONE fix for it.\n"
              "If you cannot find the root cause, stop and ask the user: show the error, what you tried, and what you\n"
              "learned. Do not edit tests or skip checks to get past it.")
        return 2
    if n == 2:
        print("WARNING - attempt 2 at the same error: %s\nAlready tried:\n%s"
              "Your next fix must be a different kind of fix, based on evidence (print the values, read the code),\n"
              "not a variation of the one above. One more miss and you must stop." % (sig, tried))
        return 1
    print("Logged attempt 1 for this error: %s" % sig)
    return 0


def cmd_status(args):
    data = _load(_root() / ".attempts" / "log.json")
    if not data["attempts"]:
        print("no attempts logged")
        return 0
    groups = {}
    for a in data["attempts"]:
        groups.setdefault(a["sig"], []).append(a["fix"])
    print("%s since the last `solved`:" % _plural(len(data["attempts"])))
    for sig, fixes in groups.items():
        print("\n%s  (%s)" % (sig, _plural(len(fixes))))
        for f in fixes:
            print("  - %s" % f)
    return 0


def cmd_solved(args):
    path = _root() / ".attempts" / "log.json"
    if path.exists():
        path.unlink()
    print("Cleared the attempt log.")
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace", **({} if stream.isatty() else {"encoding": "utf-8"}))
    p = argparse.ArgumentParser(prog="attempts.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    lg = sub.add_parser("log", help="record a fix attempt BEFORE making it")
    src = lg.add_mutually_exclusive_group(required=True)
    src.add_argument("--error", help="the failing output (last lines are enough)")
    src.add_argument("--error-file", help="file containing the failing output")
    lg.add_argument("--fix", required=True, help="the change you are about to make, in one line")
    lg.set_defaults(func=cmd_log)
    sub.add_parser("status", help="show attempts so far").set_defaults(func=cmd_status)
    sub.add_parser("solved", help="the problem is fixed; clear the log").set_defaults(func=cmd_solved)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
