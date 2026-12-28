# Progress

Claude reads this at the start of every session, and `/finish` updates it. Keep it under one page.

**Now:** stages 0 to 14 are on GitHub (pull request 2), where all 97 tests pass with real Docker. Newer, only on this laptop: adding bills, watching the steps, and a public page where visitors check their own bill, also handwritten
**Next action:** plug in, open Docker and Ollama, close the browser, then double-click `work/practice.cmd`. It carries on by itself

| Stage | Target | Merged | Notes |
| --- | --- | --- | --- |
| 0 Foundation | Tue 29 Dec | | Setup done. On GitHub since 27 Dec |
| 1 Local model | Thu 31 Dec | | Built. Proxy leak found and closed |
| 2 Agent loop | Sat 2 Jan | | Built |
| 3 Tools | Tue 5 Jan | | Built. Search by meaning alone |
| 4 Sandbox | Fri 8 Jan | | Built. Endless printing and closed Docker fixed |
| 5 Checks | Sun 10 Jan | | Built |
| 6 Approval | Tue 12 Jan | | Built. You have not tried `offgrid review` yet |
| 7 Crash recovery | Thu 14 Jan | | Built, with the match list. Run id fixed |
| 8 Tracing | Fri 15 Jan | | Built |
| 9 Evals | Tue 19 Jan | | Scoring built. Practice 2 of 10 bills. **Test set not run** |
| 10 Photos | Thu 21 Jan | | Built. Works in real Docker up to 108 MP. No real bill photographed yet |
| 11 MCP | Fri 22 Jan | | Built. Not connected to Claude Code yet |
| 12 Pipeline | Sun 24 Jan | | All three jobs pass on GitHub, and refused a test attack (pull request 1). `build-offgrid` is protected since 27 Dec: no merge unless all three pass |
| 14 The page | | | Built 28 Dec. Add a photo or PDF, sample bills, every step shown (note 7). Not tried with the real AI running, or by a shop owner |
| 13 Deploy | Sun 31 Jan | | Release file, runbook, page, README written. No release |

## Decisions made on the way

- 27 Dec 2026: Claude writes the code and explains it in `WALKTHROUGH.md`. Before, you were to write it
- 27 Dec 2026: show every match (note 4), and search by meaning alone (note 5)
- 28 Dec 2026: a page on this computer (note 6), with three.js inside the program
- 28 Dec 2026: visitors' bills are read in their own browser (note 8), with Tesseract.js and pdf.js in `site/readers/`
- 28 Dec 2026: show the steps and scores, not the model's private thinking (note 7)
- 27 Dec 2026: one Ollama model in memory. Two did not fit next to a browser

## Known problems

- The model sometimes picks a wrong product (sugar became rice). Only the match list shows it
- About 5.5 minutes a bill, the target is 5
- `print(1)` passes as a fair price. "Bill sent again" knows only one folder
- The page has its own digit network: 18 of 24 rows with real digits (before 2). Joined writing is still hard. Real receipts from a shop are still needed
- Three extra test files are in `WALKTHROUGH.md`. You must copy them into `tests/`
- The sandbox on this laptop is still the old one. Run `offgrid doctor --fix` with Docker open

## What I still find hard

- Why the sandbox needs no code scan
- Fail closed: stop and say why
- Why an approval belongs to exact words
