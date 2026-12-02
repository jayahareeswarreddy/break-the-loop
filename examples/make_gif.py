"""Regenerate examples/demo.gif from a REAL run of examples/run_demo.py.

    pip install pillow
    python examples/make_gif.py
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from termgif import render  # noqa: E402

out = subprocess.run([sys.executable, str(HERE / "run_demo.py")], capture_output=True, text=True,
                     encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8")).stdout

ERR = 'AssertionError: assert "TOTAL: $5.00" == "TOTAL: $5.00"'
script = [("out", "# The test still fails after each fix. The agent logs every attempt first."),
          ("out", "# ERR='%s'" % ERR), ("pause", 0.8)]

blocks = []  # [command line, [output lines]]
for line in out.rstrip().split("\n"):
    if line.startswith("$ "):
        blocks.append([line, []])
    elif blocks:
        blocks[-1][1].append(line)

for cmd, rest in blocks:
    shown = cmd[2:].replace("--error '%s'" % ERR, '--error "$ERR"')
    script += [("type", shown, "cmd"), ("out", "\n".join(rest).rstrip()), ("pause", 1.4)]
script[-1] = ("pause", 5)
print("frames:", render(script, str(HERE / "demo.gif"), "break-the-loop", type_ms=18, chunk=4))
