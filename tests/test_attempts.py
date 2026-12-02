import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "break-the-loop" / "scripts"
CLI = SCRIPTS / "attempts.py"
sys.path.insert(0, str(SCRIPTS))

from attempts import signature  # noqa: E402

PY_TB = '''Traceback (most recent call last):
  File "/home/u/shop/tests/test_cart.py", line 7, in test_total
    assert cart_total(items, 0.5) == 10
AssertionError: assert 19.5 == 10'''


def repo():
    d = Path(tempfile.mkdtemp(prefix="yatt-"))
    subprocess.run(["git", "init", "-q"], cwd=str(d), check=True)
    return d


def run(cwd, *args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, str(CLI), *args], cwd=str(cwd), capture_output=True,
                          text=True, encoding="utf-8", env=env)


class SignatureTests(unittest.TestCase):
    def test_same_error_with_different_numbers_lines_and_paths(self):
        other = PY_TB.replace("19.5", "19.0").replace("line 7", "line 9").replace("/home/u/shop", "C:\\work\\shop")
        self.assertEqual(signature(PY_TB), signature(other))

    def test_uses_the_error_line_not_the_traceback_frames(self):
        self.assertIn("assertionerror", signature(PY_TB))
        self.assertNotIn("file", signature(PY_TB))

    def test_different_errors_differ(self):
        self.assertNotEqual(signature("KeyError: 'name'"), signature("KeyError: 'id'"))
        self.assertNotEqual(signature("TypeError: x is None"), signature("ValueError: x is None"))

    def test_memory_addresses_and_timestamps_ignored(self):
        a = "RuntimeError: <Obj at 0x7f3a2b> failed at 2026-12-02T10:11:12"
        b = "RuntimeError: <Obj at 0x55aa01> failed at 2026-12-03T09:00:00"
        self.assertEqual(signature(a), signature(b))

    def test_bare_file_locations_ignored(self):
        base = 'AssertionError: assert "a" == "b"'
        self.assertEqual(signature(base), signature(base + "  (test_cart.py:8)"))
        self.assertEqual(signature("tests/test_cart.py:7: " + base), signature(base))

    def test_js_and_go_style_errors(self):
        js = "TypeError: Cannot read properties of undefined (reading 'map')\n    at render (/app/src/List.tsx:12:5)"
        self.assertIn("cannot read properties of undefined", signature(js))
        self.assertEqual(signature("--- FAIL: TestTotal (0.00s)\n    cart_test.go:14: got 19, want 10"),
                         signature("--- FAIL: TestTotal (0.01s)\n    cart_test.go:15: got 18, want 10"))


class CliTests(unittest.TestCase):
    def test_first_attempt_ok_second_warns_third_stops(self):
        d = repo()
        r1 = run(d, "log", "--error", PY_TB, "--fix", "subtract discount*subtotal")
        self.assertEqual(r1.returncode, 0, r1.stderr)
        self.assertIn("attempt 1", r1.stdout)
        r2 = run(d, "log", "--error", PY_TB.replace("19.5", "19.0"), "--fix", "use 1-discount")
        self.assertEqual(r2.returncode, 1)
        self.assertIn("subtract discount*subtotal", r2.stdout)  # shows what was already tried
        r3 = run(d, "log", "--error", PY_TB, "--fix", "round the result")
        self.assertEqual(r3.returncode, 2)
        self.assertIn("STOP", r3.stdout)
        self.assertIn("root cause", r3.stdout.lower())

    def test_many_different_errors_is_whack_a_mole(self):
        d = repo()
        errors = ["ValueError: bad date", "KeyError: 'user'", "TypeError: x is None",
                  "ImportError: no module named yaml", "AssertionError: totals differ", "OSError: disk full"]
        codes = [run(d, "log", "--error", e, "--fix", "f%d" % i).returncode for i, e in enumerate(errors)]
        self.assertEqual(codes[:5], [0, 0, 0, 0, 0])
        self.assertEqual(codes[5], 2)

    def test_status_and_solved(self):
        d = repo()
        run(d, "log", "--error", PY_TB, "--fix", "first idea")
        out = run(d, "status").stdout
        self.assertIn("first idea", out)
        self.assertIn("1 attempt", out)
        self.assertEqual(run(d, "solved").returncode, 0)
        self.assertIn("no attempts", run(d, "status").stdout)

    def test_log_is_git_ignored_and_at_repo_root(self):
        d = repo()
        (d / "src").mkdir()
        run(d / "src", "log", "--error", "X: y", "--fix", "z")
        data = json.loads((d / ".attempts" / "log.json").read_text(encoding="utf-8"))
        self.assertEqual(data["attempts"][0]["fix"], "z")
        st = subprocess.run(["git", "status", "--porcelain"], cwd=str(d), capture_output=True, text=True).stdout
        self.assertNotIn(".attempts", st)

    def test_error_from_file(self):
        d = repo()
        (d / "err.txt").write_text(PY_TB, encoding="utf-8")
        r = run(d, "log", "--error-file", "err.txt", "--fix", "x")
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
