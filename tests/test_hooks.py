import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "hooks" / "loop_hook.py"
FAIL = "FAILED tests/test_cart.py::test_receipt - AssertionError: assert 19.5 == 10\n1 failed in 0.1s"


def call(cwd, mode, payload):
    p = subprocess.run([sys.executable, str(HOOK), mode], input=json.dumps(payload), cwd=str(cwd),
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, (json.loads(p.stdout) if p.stdout.strip() else {})


def bash(cwd, cmd, out):
    return call(cwd, "post", {"hook_event_name": "PostToolUse", "cwd": str(cwd), "tool_name": "Bash",
                              "tool_input": {"command": cmd}, "tool_response": {"stdout": out, "stderr": ""}})


def ctx(res):
    return res[1].get("hookSpecificOutput", {}).get("additionalContext", "")


class LoopHookTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        subprocess.run(["git", "init", "-q"], cwd=str(self.d))

    def test_same_failure_warns_then_stops(self):
        r1 = bash(self.d, "pytest -q", FAIL)
        r2 = bash(self.d, "pytest -q", FAIL.replace("19.5", "19.0"))
        r3 = bash(self.d, "python -m pytest -q", FAIL)
        self.assertEqual([r[0] for r in (r1, r2, r3)], [0, 0, 0])
        self.assertEqual(ctx(r1), "")
        self.assertIn("2nd", ctx(r2))
        self.assertIn("STOP", ctx(r3))

    def test_passing_run_resets(self):
        bash(self.d, "pytest -q", FAIL)
        bash(self.d, "pytest -q", FAIL)
        bash(self.d, "pytest -q", "3 passed in 0.1s")
        self.assertEqual(ctx(bash(self.d, "pytest -q", FAIL)), "")

    def test_failed_command_event_is_counted(self):
        # a non-zero exit reaches the hook as PostToolUseFailure with an `error` string
        def failed(err, **extra):
            return call(self.d, "post", dict({"hook_event_name": "PostToolUseFailure", "cwd": str(self.d),
                                              "tool_name": "Bash", "tool_input": {"command": "npm test"},
                                              "error": err}, **extra))
        err = "Exit code 1\nError: Cannot find module 'express'"
        self.assertEqual(ctx(failed(err)), "")
        self.assertEqual(ctx(failed(err, is_interrupt=True)), "")
        r2 = failed(err)
        self.assertIn("2nd", ctx(r2))
        self.assertEqual(r2[1]["hookSpecificOutput"]["hookEventName"], "PostToolUseFailure")
        self.assertIn("STOP", ctx(failed(err)))

    def test_state_dir_kept_out_of_git(self):
        bash(self.d, "pytest -q", "3 passed in 0.1s")
        self.assertFalse((self.d / ".attempts").exists())
        bash(self.d, "pytest -q", FAIL)
        status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=str(self.d),
                                capture_output=True, text=True).stdout
        self.assertTrue((self.d / ".attempts" / "auto.json").exists())
        self.assertNotIn(".attempts", status)

    def test_non_test_commands_ignored(self):
        for _ in range(3):
            r = bash(self.d, "ls missing", "ls: cannot access 'missing': No such file or directory")
        self.assertEqual(ctx(r), "")

    def test_session_start_bootstrap_and_bad_input(self):
        self.assertIn("break-the-loop", ctx(call(self.d, "session", {"hook_event_name": "SessionStart"})))
        p = subprocess.run([sys.executable, str(HOOK), "post"], input="not json", capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)


if __name__ == "__main__":
    unittest.main()
