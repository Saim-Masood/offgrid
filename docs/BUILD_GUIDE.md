# Build guide: from an empty head to a released product

You will plan with Claude, write the important code yourself, and let Claude review it. One stage at a time, 0 to 13.

**Start with `docs/stages/00-foundation.md`.** Read this page first. It takes 15 minutes.

## Why plan first

Claude can write this whole project in an hour. You would learn nothing, and the first interview question would show it. It also makes the usual mistake faster: building the wrong thing well.

A plan is cheap to change. Code is not. **Your job is to be the architect: you decide, Claude advises, and nothing is built until you understand it.**

## The files, and who they are for

| File | For | Think of it as |
| --- | --- | --- |
| `CLAUDE.md` | Claude, every session | The house rules |
| `docs/ARCHITECTURE.md` | Both of you | The drawing of the building |
| `docs/stages/NN.md` | Both, one at a time | Today's work order |
| `docs/PROGRESS.md` | The next session | The handover note between shifts |
| `docs/SECURITY.md` | You | Who might break in, and how |
| `LEARNING.md` | You alone | Your diary. Claude never writes it |

**Why so many small files and not one long one?** Claude reads `CLAUDE.md` in every session, and long instructions are followed less well. So it holds only what is always true. Everything else is read when it is needed.

**Why `PROGRESS.md`?** A new session remembers nothing. This page tells it where you are, in ten seconds.

## The loop for every stage

```text
/stage N  ->  predict  ->  read the plan  ->  approve or push back
                                                    |
     merge  <-  pull request  <-  /finish N  <-  you write, test by test
```

### 1. Open it in plan mode

```powershell
git switch main; git pull
claude
```

This project starts in plan mode by itself. **Check that the status bar says `plan mode on`.** If not, press `Shift+Tab` until it does. In the VS Code panel, choose **Plan** in the mode menu, because it does not read this project's setting.

Type `/stage 3`. Claude teaches the idea and asks you to predict what breaks. Answer before you read on.

In plan mode Claude reads and thinks, and its editing tools are normally blocked. It can still ask to run a command. Read each one before you allow it.

### 2. Judge the plan like an architect

Do not just press yes. A plan must answer five questions:

1. **What exactly will exist at the end?**
2. **Which test proves each step?** "Test it" is not an answer. `test_only_offered_prices_can_be_chosen` is.
3. **Who writes what?** The blanks are yours.
4. **What was the other choice, and why not?**
5. **What was left out on purpose?**

| Weak plan | Strong plan |
| --- | --- |
| "Implement the sandbox with proper security" | "Step 2, you: add `--network=none`. Proof: the web request in `test_attacks_fail` is refused" |
| "Add error handling" | "A price that was not offered comes back as `line 2: choose from ...`" |
| Eight new files | The two files this stage names |

Compare it with **"Say no if"** in the stage file. Then push back. Good sentences to use:

- "What would you delete from this plan?"
- "Which step is most likely to fail on my laptop?"
- "Explain step 3 as if I had to teach it tomorrow."
- "You planned something this stage does not need. Why?"

To edit the plan yourself, press `Ctrl+G`.

### 3. Approve it, the right way

Claude will offer choices. **Take "Yes, manually approve edits".** The first option lets Claude edit without asking you, and you would become a spectator. If you are not ready, take "No, keep planning".

Careful: while the choices are on the screen, `Shift+Tab` approves the plan. Press `Esc` first if you only want to leave.

### 4. Build it, one test at a time

Claude gives you step 1 and a hint. **You type the code.** Run the one test, then ask for a review. Red, green, clean, next.

Stuck for 20 minutes? Say "bigger hint". Still stuck? Say "I'm stuck, show me", then close the answer and write it again from memory.

If the plan turns out to be wrong, that is normal. Say **"Stop. Back to plan mode."** Do not repair a bad plan with clever code.

### 5. Close it

Type `/finish 3`. Claude runs the tests, reviews your code and quizzes you. Then:

```powershell
git add -A; git commit -m "Find prices by spelling and meaning"
git push -u origin 03-tools
gh pr create --fill
```

Read your own changes on GitHub as if a stranger wrote them. Merge. Write five lines in `LEARNING.md`.

**Then type `/clear`, or close Claude.** Each stage deserves a fresh start. `PROGRESS.md` carries what matters, and shorter conversations use less of your Pro limit.

## The stages

| Stage | You build | You learn | Time |
| --- | --- | --- | --- |
| 0 Foundation | Nothing: you plan | Architecture, reading a system | 2 h |
| 1 Local model | Talk to a model with no internet | HTTP, tokens, privacy | 2 h |
| 2 Agent loop | The heart of the harness | What an agent really is | 2 h |
| 3 Tools | Price search and three tools | RAG, checking what a model sends | 4 h |
| **First working agent** | *watch it read a bill* | | |
| 4 Sandbox | A locked container | Docker, isolation | 3 h |
| 5 Checks | The arithmetic | Never trusting the model | 2.5 h |
| 6 Approval | A person decides | Least privilege, digests | 1.5 h |
| **First safe agent** | *it finds a real mistake* | | |
| 7 Crash recovery | Survive a power cut | Transactions, state | 2.5 h |
| 8 Tracing | See every step | Observability | 1 h |
| 9 Evals | Honest numbers | Baselines, statistics | 3 h, plus nights |
| **First proven agent** | *you can defend its score* | | |
| 10 Photos | Paper bills | Untrusted files, vision models | 2.5 h |
| 11 MCP | A plug for other AI apps | A standard, and its dangers | 1.5 h |
| 12 Pipeline | A robot that checks every change | CI, supply chain | 3 h |
| 13 Deploy | Release, page, runbook, a real shop | CD, handover, customers | 5 h |

That is about 36 hours of work. The order is not random: **make it work, make it safe, prove it, then ship it.** Stop after any bold line and you still have something to show.

## When things go wrong

| What happens | Do this |
| --- | --- |
| Claude starts writing your code | "Stop. Read CLAUDE.md, the mentor part." |
| Claude forgot something from yesterday | "Read docs/PROGRESS.md." If it is not there, write it there |
| The conversation is long and answers get worse | `/finish` or update `PROGRESS.md`, then `/clear` |
| A test looks wrong | Ask why it exists before you doubt it. The tests are locked for Claude |
| You have fixed the same bug three times | Back to plan mode: "What are we both assuming that is false?" |
| You hit the usage limit | Good time to read the book chapter, or write `LEARNING.md` |
| A great new idea | One line in `LATER.md`. Then back to work |

## You are done when you can answer these without notes

1. What is an agent, in two sentences?
2. Why does the model never decide whether a price is wrong?
3. Name four sandbox locks and the attack each one stops.
4. The power goes out in the middle of a bill. What happens?
5. Your harness caught X and the plain script caught 67. Was the AI worth it?
6. What is the weakest part of Offgrid?
7. How would you run this for 500 shops?
