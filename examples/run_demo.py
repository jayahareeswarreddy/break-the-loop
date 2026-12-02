"""Reproducible demo: an agent tries three variations of the same fix.

    python examples/run_demo.py
"""
import os
import subprocess
import sys
import tempfile

CLI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "break-the-loop",
                   "scripts", "attempts.py")
ERR = 'AssertionError: assert "TOTAL: $5.00" == "TOTAL: $5.00"'
FIXES = ['change fmt() to "%.2f" with a leading "$"', 'strip() the receipt string',
         'rebuild receipt with an f-string']


def main():
    d = tempfile.mkdtemp(prefix="btl-demo-")
    subprocess.run(["git", "init", "-q"], cwd=d, check=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    for i, fix in enumerate(FIXES):
        err = ERR if i == 0 else ERR + "  (test_cart.py:%d)" % (7 + i)
        print('$ attempts.py log --error \'%s\' --fix \'%s\'' % (ERR, fix))
        r = subprocess.run([sys.executable, CLI, "log", "--error", err, "--fix", fix], cwd=d,
                           capture_output=True, text=True, encoding="utf-8", env=env)
        print(r.stdout.rstrip())
        print("(exit code %d)\n" % r.returncode)
    return 0


if __name__ == "__main__":
    sys.exit(main())
