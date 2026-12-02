import re
import subprocess
import sys
import unittest

from helpers import SKILL


class SkillTests(unittest.TestCase):
    def test_frontmatter_and_commands(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        front, body = text[4:].split("\n---\n", 1)
        self.assertIn("name: break-the-loop", front)
        desc = re.search(r"^description:\s*(.+)$", front, re.M).group(1)
        self.assertTrue(desc.startswith("You MUST use this"), desc[:40])
        self.assertLessEqual(len(desc), 1024)
        self.assertLessEqual(len(body.splitlines()), 110)
        help_text = subprocess.run([sys.executable, str(SKILL / "scripts" / "attempts.py"), "--help"],
                                   capture_output=True, text=True).stdout
        listed = set(re.search(r"\{([a-z,]+)\}", help_text).group(1).split(","))
        used = set(re.findall(r"attempts\.py (\w+)", body))
        self.assertTrue(used)
        self.assertLessEqual(used, listed)


if __name__ == "__main__":
    unittest.main()
