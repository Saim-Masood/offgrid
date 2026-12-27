# Stage 7. Survive a power cut

| Branch | Time | Files | Tests |
| --- | --- | --- | --- |
| `07-crash-recovery` | 2.5 h | `journal.py` | `tests/test_07_crash.py` |

**At the end you have:** Kill it at any moment, run the same command, and it carries on without asking the model anything twice.

## The plan

Start Claude in plan mode and type `/stage 7`.

**A good plan has:**

- A list of every moment the power could go, and what is on disk at each one
- What goes into the run id, and why
- A real test: closing the window

**Say no if:**

- It saves only at the end of a bill
- It saves messages and state separately
- It repairs a broken run instead of continuing it

## Build

**Idea:** a full test takes hours, and the electricity will go. Write down every step before starting the next, like a shopkeeper's ledger.

**Write** `run_id`, `Journal.save` and `Journal.load` in `journal.py`.

**Now really do it.** The `check` command works from today:

```powershell
uv run offgrid check data/practice/bills --prices data/practice/prices.csv
```

Close the terminal window in the middle. Run the same command again. It should skip finished bills and carry on inside the half-done one.

- **Why one database transaction for messages and state:** if they were saved apart, a cut between them would leave a conversation that disagrees with the facts.
- **Why the run id is a hash of everything:** if you change the prompt, old answers must not be reused. A new prompt is a new run by itself.
- **Why SQLite:** one file, nothing to install, safe against power cuts. **PostgreSQL** is for many users at once. You will use it in Moving Target.


## Done when

- [ ] All 11 tests pass
- [ ] You closed the terminal in the middle, and it carried on

## Interview questions

1. The power goes after the model answers but before the tool runs. What happens?
2. Why is the run id a hash?
3. When would you move from SQLite to PostgreSQL?
