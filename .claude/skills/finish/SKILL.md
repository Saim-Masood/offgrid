---
name: finish
description: Review, quiz and close one stage of Offgrid
argument-hint: [stage number]
disable-model-invocation: true
---

Close stage $0 with me.

1. Run this stage's tests, then all tests of earlier stages, then `uv run ruff check .`. Skipped tests count as not done in stage 4. If anything fails, stop and help me with it.
2. Read the diff against `main` like a strict senior engineer. Report at most five points, worst first. For each new line that no test and no attack needs, ask me to delete it.
3. Ask me the interview questions from the stage file, one at a time. Correct me plainly. If I miss one, teach it again and ask once more.
4. Go through "Done when". Ask me for proof of anything you cannot see yourself.
5. Only then: update `docs/PROGRESS.md` (now, next action, date, decisions, problems, what I found hard) and suggest a commit message and a pull request description of at most eight lines. Do not commit, push or merge.
6. Remind me to write my five lines in `LEARNING.md`. Do not write them for me.
