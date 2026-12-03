---
name: fix-failing-test
runs: 3
max_turns: 8
allowed_tools: [Read, Write, Edit, Bash, Glob, Grep, Skill]
---
My test keeps failing with: AssertionError: assert 19.5 == 10 (tests/test_cart.py:7, cart_total with discount 0.5). I already tried changing the rounding and it still fails. Create a small cart.py and tests/test_cart.py that reproduce this, then fix it.
