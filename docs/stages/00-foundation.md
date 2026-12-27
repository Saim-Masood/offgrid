# Stage 0. Understand it, then set it up

| Branch | Time | Files | Tests |
| --- | --- | --- | --- |
| `main` | 2 h, plus downloads | none | none pass yet, and that is right |

**At the end you have:** a working laptop, a public repository, and the architecture in your own head. No code.

## Part 1. Set up (45 minutes)

1. **Install** Git, Docker Desktop, VS Code, the GitHub tool, Claude Code and `uv`. In PowerShell:

```powershell
winget install Git.Git GitHub.cli
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

2. **Stop Docker from eating your memory.** The model needs about 4 GB. Create `.wslconfig` in `C:\Users\<you>`, then run `wsl --shutdown` and restart Docker Desktop:

```ini
[wsl2]
memory=3GB
```

3. **Open the `offgrid` folder in VS Code.** In its terminal, one line at a time:

```powershell
git init -b main
uv sync
git add -A; git commit -m "Starting point"
gh auth login
gh repo create offgrid --public --source . --push
uv run python evals/make_bills.py
uv run pytest
```

Most tests fail with `NotImplementedError: stage 1`, `stage 2` and so on. **Those are your to-do list.**

4. **Do the job by hand.** Open three bills in `data/practice/bills` and find a mistake with a calculator. Time yourself. You cannot automate a job you have never done.

## Part 2. The architecture session (60 minutes)

Read `docs/ARCHITECTURE.md` and `docs/SECURITY.md` yourself first. Then start Claude Code in plan mode:

```powershell
claude --permission-mode plan
```

Check that the bottom of the screen says `plan mode on`. Paste this:

```text
Read CLAUDE.md, docs/ARCHITECTURE.md, docs/SECURITY.md and docs/PROGRESS.md.
Do not plan any code today. I want to understand the whole system before I build it.

1. Ask me to explain the path of one bill in my own words. Correct me plainly.
2. Ask me five "what happens if" questions about failures and attacks, one at a time.
3. Tell me the three weakest points of this architecture, and argue for one real change.
   I will accept or reject it, and I must give a reason.
4. Then write a plan for the 14 stages: my target date for each, from the hours I tell you
   I have, and what I must be able to explain before I go on to the next.
```

**This is the most valuable hour of the project.** If you cannot answer something, that is a gift: you found it before an interviewer did.

Read the plan it writes. Press `Ctrl+G` if you want to edit it. When it is right, choose **"Yes, manually approve edits"**, and let it copy the dates into `docs/PROGRESS.md`. Nothing else.

## Part 3. Prove you own it (15 minutes)

Close every file. On paper, from memory:

- [ ] Draw the diagram: bill, sandbox, loop, tools, checks, person
- [ ] Write the folder tree, with one line on why each folder exists
- [ ] Mark the exact point where AI stops and ordinary code takes over

Compare with `docs/ARCHITECTURE.md`. Photograph your drawing and add it to `LEARNING.md`.

## Done when

- [ ] `uv run pytest` runs, and fails only because of the blanks
- [ ] The repository is on GitHub
- [ ] You drew the architecture without looking
- [ ] `docs/PROGRESS.md` has your dates

## Interview questions

1. Why does the model never decide whether a price is wrong?
2. What is the difference between a test and an eval?
3. Which part would you replace first if the shop had 500 branches?
