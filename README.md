# break-the-loop

**Stop Claude Code, Codex, Cursor and OpenClaw from trying the same failing fix over and over.**

![Demo: attempt 1, a warning on attempt 2, STOP on attempt 3](examples/demo.gif)

A test fails. The agent tries a fix, and it still fails. It tries a slightly different version of the same fix, then another. Twenty minutes and a pile of tokens later, it's still going in circles, and it may finally "fix" the problem by weakening the test.

`break-the-loop` is an agent skill plus a tiny, dependency-free script. Before every fix attempt, the agent logs the error and the fix it's about to make. The script recognises when it's **the same error again**, even when line numbers, values, paths or memory addresses differ, and enforces one rule:

- **Attempt 1:** go ahead.
- **Attempt 2 at the same error:** a warning, plus the list of fixes already tried. The next fix must be a *different kind* of fix, based on evidence.
- **Attempt 3, or 6 attempts in a row without solving it:** **STOP.** No more guessing. The agent switches to root-cause mode (reproduce, print the real values, read the code path, name the cause with evidence) or asks you.

[![ci](https://github.com/jayahareeswarreddy/break-the-loop/actions/workflows/ci.yml/badge.svg)](https://github.com/jayahareeswarreddy/break-the-loop/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.8%2B-blue)
![deps](https://img.shields.io/badge/dependencies-0-brightgreen)
![license](https://img.shields.io/badge/license-MIT-green)

## Install

**Any agent** (Claude Code, Codex, Cursor, OpenCode and 75+ more, via [skills.sh](https://skills.sh)):

```bash
npx skills add jayahareeswarreddy/break-the-loop
```

**Claude Code** (plugin):

```bash
claude plugin marketplace add jayahareeswarreddy/break-the-loop
claude plugin install break-the-loop@break-the-loop
```

The plugin also installs **hooks**: after every test or build command, a hook counts repeated failures with the same error signature *by itself*. On the 2nd repeat it adds a warning, and on the 3rd a STOP. Loop detection works even if the agent never logs an attempt.

**Claude Code, Codex, OpenClaw** (installer):

```bash
git clone https://github.com/jayahareeswarreddy/break-the-loop
cd break-the-loop
./install.sh            # macOS / Linux / Git Bash
.\install.ps1           # Windows PowerShell
```

**Manual:** copy `skills/break-the-loop/` into `~/.claude/skills/`, `~/.agents/skills/` or your agent's skills folder.

**Recommended:** agents decide for themselves when to load a skill, so add this line to `~/.claude/CLAUDE.md` or `AGENTS.md`:

```markdown
When fixing any failure, use the break-the-loop skill: log each fix attempt before making it and follow its exit code.
```

## How it works

```
attempts.py log --error "<failing output>" --fix "<the change I'm about to make>"   # before each fix
attempts.py status                                                                  # what was tried
attempts.py solved                                                                  # fixed: clear the log
```

- **Error signature:** the script picks the real error line (not the traceback frames), lowercases it, and drops numbers, `file:line` locations, paths, hex addresses and timestamps. `AssertionError: assert 19.5 == 10` at line 7 and `AssertionError: assert 19.0 == 10` at line 9 are the same failure.
- **Exit codes:** 0 means go ahead, 1 means second try (a different kind of fix is required), 2 means STOP.
- **Whack-a-mole:** fix A breaks B, fixing B breaks C. That's still a loop, and six attempts without `solved` also stops it.
- **Never cheat:** the skill forbids getting past a loop by skipping tests, loosening assertions, swallowing exceptions or hardcoding the expected value.
- The log lives in `.attempts/log.json` at the repo root, and is kept out of git automatically.

## Proof

- **Tests:** 19 unit and CLI tests on Linux, macOS and Windows.
- **Demo:** `python examples/run_demo.py` runs three variations of the same fix and shows attempt 1 → WARNING → STOP. The GIF above is generated from that run.
- **Real agent run:** Claude Code on a test that fails because of an invisible non-breaking space. See [examples/real-agent-runs.md](examples/real-agent-runs.md).

## FAQ

### Claude Code keeps trying the same fix / is stuck in a loop

That's exactly this. After two misses at the same error, the agent has to stop guessing and either find the cause with evidence or ask you.

### Why not just tell the agent "don't loop" in a prompt?

Each retry looks like a new, reasonable idea from the inside. A log that counts attempts by error signature makes the loop visible, and a non-zero exit code is much harder to rationalise away.

### Does it slow down normal fixing?

No. Logging an attempt is one command, and the first attempt always goes ahead.

## Part of a series

- [only-what-i-asked](https://github.com/jayahareeswarreddy/only-what-i-asked): stops agents from changing what you didn't ask for
- [where-we-left-off](https://github.com/jayahareeswarreddy/where-we-left-off): agents continue where you left off between sessions

## License

MIT
