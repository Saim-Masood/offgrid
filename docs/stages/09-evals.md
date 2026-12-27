# Stage 9. Measure it honestly

| Branch | Time | Files | Tests |
| --- | --- | --- | --- |
| `09-evals` | 3 h, plus a night or two | `evals/score.py` | `tests/test_09_evals.py` |

**At the end you have:** A number you can defend, next to a plain script and the model on its own.

## The plan

Start Claude in plan mode and type `/stage 9`.

**A good plan has:**

- What counts as caught and as a false alarm, written before the code
- One change per practice run
- How long the test run will take, from ten timed practice bills

**Say no if:**

- It tunes anything after seeing the test set
- It hides the bills that did not finish
- It writes a number in the README that no run produced

## Build

**Read:** *AI Engineering*, chapters 3 and 4.

**Idea:** "it works" is an opinion. **Write** `score` in `evals/score.py`. Then compare three ways:

```powershell
uv run python -m evals.run script
uv run python -m evals.run alone
uv run python -m evals.run harness
```

These use the ten practice bills. Read the traces of the bills it got wrong, change **one** thing, and run again. Write every try in `docs/RESULTS.md`.

**The exam is fair.** I tested it with a perfect reader: it catches all 120 mistakes with no false alarms. On the test set, the script with no AI catches 67 of the 100 ordinary mistakes with 28 false alarms, because it knows only four of the six bill layouts. **That is the number to beat.**

**When you stop improving,** commit, and run the test set once:

```powershell
uv run python -m evals.run harness --set test
uv run python -m evals.run alone --set test
uv run python -m evals.run script --set test
```

The test set has 100 bills. I estimate 2 to 3 minutes per bill for the harness, so 3 to 5 hours. **Time ten practice bills first.** Start it before you sleep, with the laptop plugged in and sleep mode off. If it stops, run it again and it carries on.

- **Why two sets:** if you tune on the exam questions, your score means nothing. Look at the test set only once.
- **Why a script and the model alone:** without them, "85 caught" says nothing about your harness.
- **Why a range:** 10 of 10 could still be a 72% system that got lucky.
- **If the harness does not win,** write that down. An honest surprise is a better interview story than a perfect table.

Read ten failures by hand. Then write decision note 3 and the cost estimate in `docs/ARCHITECTURE.md`.

## Done when

- [ ] All 6 tests pass
- [ ] The test set was run once, after the last change
- [ ] Ten failures are read and explained
- [ ] Decision note 3 and the cost estimate are written

## Interview questions

1. Your harness caught X and the script 67. Was the AI worth it?
2. Why two sets?
3. What do your numbers not prove?
