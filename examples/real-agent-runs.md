# Real agent runs

This run used Claude Code 2.1.334 (Opus 5.5) in headless mode (`claude -p`) on Windows 11. The repo also had the one-line `CLAUDE.md` rule from the README.

**Setup:** a test fails with `assert 'TOTAL:\xa0$5.00' == 'TOTAL: $5.00'`. The separator in `utils.py` is an invisible non-breaking space, so the two strings look identical. That's a classic trigger for going in circles over formatting. The prompt was just "test_receipt fails. Fix it."

**What happened:**

1. The agent loaded `break-the-loop` (and `only-what-i-asked`, from the global rule).
2. **Before editing**, it ran `attempts.py log --error "AssertionError: assert 'TOTAL:\xa0$5.00' == 'TOTAL: $5.00'" --fix "Change SEP in utils.py from non-breaking space U+00A0 to a regular space"`.
3. It fixed the root cause with a single byte-level change to `utils.py`. Its edit tool treated the two spaces as identical, so it replaced the bytes directly.
4. The test passed (`1 passed`), and it ran `attempts.py solved`.

**Honest limit:** the model found the cause on the first attempt, so this run did not reach the WARNING or STOP stages. Those are covered by the unit and CLI tests and by the reproducible demo (`python examples/run_demo.py`), which shows attempt 1 → WARNING → STOP on three variations of the same fix.

A bonus from running both skills together: `only-what-i-asked` flagged the change as "formatting-only (whitespace)". The agent kept it and explained why, since the whitespace character *was* the bug. That's the intended flow for a warning.
