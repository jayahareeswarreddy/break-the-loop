---
name: break-the-loop
description: You MUST use this whenever you are fixing a failure - a failing test, build error, crash, exception, wrong output - before each fix attempt, in any coding agent. It logs every attempt by error signature, warns on the second try at the same error, and after two misses forces you to stop guessing and find the root cause (or ask the user) instead of retrying variations of the same fix, which wastes the user's time and tokens.
license: MIT
---

# Break the loop

The most expensive thing a coding agent does is loop: a fix fails, the agent tries a slightly different version of it, that fails too, and it keeps going. Each variation looks reasonable in the moment. This skill makes the loop visible with a log, and enforces a hard rule: **two misses at the same error, then stop and find the cause.**

`<skill dir>` is the folder this file is in. Use `python3` if `python` is not found.

## Before every fix attempt

Run the failing command, then **before** you edit anything:

```
python <skill dir>/scripts/attempts.py log --error "<last lines of the error output>" --fix "<the change you are about to make>"
```

For long output, save it to a file and pass `--error-file <file>`. The script works out an error signature: two failures count as the same error when they differ only in numbers, line numbers, paths or memory addresses. It then answers with an exit code:

- **0** - first attempt at this error. Make the fix.
- **1** - second attempt at the same error. It shows what you already tried. Your next fix must be a **different kind** of fix, based on evidence (print the actual values, read the code), not a variation of the last one.
- **2 - STOP.** Either this is the third attempt at the same error, or six attempts in a row have not solved the problem, with each fix uncovering a new failure. Do not edit code. Switch to root-cause mode.

## Root-cause mode (after STOP)

1. Reproduce the failure with the smallest command possible.
2. Observe instead of guessing: print or log the real values at the failing point.
3. Read the code path from the input to the failure.
4. Write down the root cause and the evidence for it, then make **one** fix aimed at that cause, and log it with `attempts.py log`.

If you still cannot find the cause, **stop and ask the user**. Show the error, the attempts (`python <skill dir>/scripts/attempts.py status`), and what you learned. A clear question is better than another guess.

Never get past a loop by weakening the check: no skipping or deleting tests, loosening assertions, catching and ignoring the exception, or hardcoding the expected value.

## When it is fixed

Run the full check again (tests, build). When it passes:

```
python <skill dir>/scripts/attempts.py solved
```

This clears the log so the next problem starts fresh. In your final message, mention how many attempts it took if more than one, and what the root cause was.

## Notes

- The log lives in `.attempts/log.json` at the repository root and is kept out of git automatically.
- Log the attempt before editing, not after. The point is to see the pattern before you repeat it.
- One error that keeps changing shape (fix A breaks B, fixing B breaks C) is still a loop. That is what the six-attempts limit catches.
