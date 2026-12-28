# Project guide: what every file is for, and how to start your own

This page answers five questions:

1. [What are all these files?](#1-the-picture-in-one-minute)
2. [What is `pyproject.toml`?](#4-pyprojecttoml-line-by-line)
3. [How do I start a project well?](#5-start-a-project-from-an-empty-folder)
4. [How do I know which files and parts I need?](#6-which-files-do-i-need)
5. [What else could we have used?](#8-every-choice-so-far-and-the-alternatives)

How each stage was *built* is in [WALKTHROUGH.md](WALKTHROUGH.md). The design is in [ARCHITECTURE.md](ARCHITECTURE.md).

**"I removed it" means I really did.** On 28 December 2026 I took away settings and small files, one at a time, in a private copy, and ran the program, 49 of the tests and the style check. Some of them turned out not to be needed. This page says so.

---

## 1. The picture in one minute

Think of the project as a small company.

| In the company | In the project | Why it is separate |
| --- | --- | --- |
| The workers | `src/offgrid/` | The only part a user receives |
| The inspector | `tests/` | Asks "does it do what we promised?" Yes or no |
| The exam | `evals/` | Asks "how good is the AI?" A score |
| The registration paper | `pyproject.toml` | Name, version, needs. Tools read it first |
| The exact shopping receipt | `uv.lock` | Everybody gets the same packages |
| The guard at the gate | `.github/` | Checks every change, also when you are tired |
| The library | `docs/`, `README.md` | Why things are as they are |
| The assistant's house rules | `CLAUDE.md`, `.claude/` | Claude forgets everything between sessions |
| Locked drawers | `data/`, `work/`, `private/` | Never go to GitHub |

**One idea explains most of it: things that change for different reasons live in different places.**

## 2. The folder tree

**P** = nearly every Python project has this. **A** = here because it is an AI agent. **C** = only for working with Claude. **T** = made by a tool, never edit it.

```text
offgrid/
├── README.md              P   the front door: what it is, how to install it
├── pyproject.toml         P   the project's identity and settings
├── uv.lock                P T the exact version of every package
├── .gitignore             P   what must never be uploaded
├── src/offgrid/           P   the program, 14 files and a Dockerfile
├── tests/                 P   97 tests
├── .github/workflows/     P   the robot that checks every change
├── docs/                  P   design, security, results, runbook
├── site/index.html            the public page
├── evals/                 A   fake bills, and the measurements
├── LATER.md                   ideas that are not for today
├── LEARNING.md                your diary. Claude never writes it
├── CLAUDE.md              C   rules read in every session
├── .claude/               C   Claude's settings and your own commands
│
│   not on GitHub:
├── data/                  A T fake bills. A command makes them again
├── work/                    T the journal, results, saved vectors
├── private/                   real bills. Not made yet
├── .venv/                 P T the installed packages
├── .git/                  P T the whole history
└── __pycache__/ .pytest_cache/ .ruff_cache/   T   saved work. Safe to delete
```

**For your next project, copy the P lines.** Add the others only when you need them.

---

## 3. Every file, one by one

### In the main folder

| File | What it is | Who reads it | Without it |
| --- | --- | --- | --- |
| `README.md` | The first page a visitor sees | People, GitHub | Nobody knows what this is |
| `pyproject.toml` | Identity and settings. See [part 4](#4-pyprojecttoml-line-by-line) | `uv`, `pytest`, `ruff` | Not a project, only loose files |
| `uv.lock` | Exact versions, with a **hash** (a fingerprint) of each download | `uv` | `uv sync --frozen` stops: "Unable to find lockfile". That is what the pipeline runs |
| `.gitignore` | Files Git must not see | Git | Your bills and 100+ generated files could go to GitHub |
| `CLAUDE.md` | The house rules, short on purpose | Claude, every session | Every session starts by guessing |
| `LATER.md` | Good ideas for another day | You | You build them today, and finish nothing |
| `LEARNING.md` | Your own words | You | You cannot see what you learned |

### `src/offgrid/`: the program

`src` means **source**: what people write, before anything is built. Read the files in this order.

| File | Its one job | Why it is alone |
| --- | --- | --- |
| `case.py` | The facts about one bill: lines, total, chosen prices | Everybody uses these shapes, so they depend on nothing |
| `config.py` | Settings, and refusing other computers | One place to look and to change |
| `model.py` | Talk to Ollama | Change the AI, and only this file changes |
| `loop.py` | Ask, do, tell, repeat | It does not know what a bill is |
| `prices.py` | Find the right price on the list | You can measure the search alone |
| `tools.py` | The only things the model may do | One door to guard |
| `sandbox.py` | The locked container | The most dangerous work, in one small file you can check |
| `checks.py` | All judging, no AI | It does not know a model exists, so no trick on a bill reaches it |
| `approval.py` | Waiting list, yes or no, the letter | A person's decision, far from the model |
| `journal.py` | Save every step | Change how you save, and nothing else changes |
| `trace.py` | Show what happened | It only reads, so it can break nothing |
| `inbox.py` | Open text, PDFs and photos | Strangers' files enter here and nowhere else |
| `mcp_server.py` | Let other AI apps ask questions | A second door, with less power |
| `cli.py` | The commands you type. **CLI** = command line interface | Connects all the others, and holds no rules itself |
| `Dockerfile` | The recipe for the container: Python, two packages, a user without power | It must travel with the program, so `offgrid doctor --fix` can build it |
| `__init__.py` | Empty. Says "this folder is a **package**" (code you can import) | See below |

**The empty `__init__.py` files, tested:**

| Removed from | What happened |
| --- | --- |
| `src/offgrid/` | Everything still worked. Modern Python accepts a folder without it |
| `evals/` | The same |
| `tests/` | **Four test files broke.** They write `from .conftest import ...`, and the dot needs a real package |

Keep all three. They cost nothing and tell readers what the folder is. But now you know which one does work.

### `tests/`: the promises

| File | What it is |
| --- | --- |
| `test_01_model.py`, `test_02_loop.py`, `test_03_tools.py`, `test_04_sandbox.py`, `test_05_checks.py`, `test_06_approval.py`, `test_07_crash.py`, `test_08_trace.py`, `test_09_evals.py`, `test_10_files.py`, `test_11_mcp.py` | One file per stage. `pytest` finds them because the names start with `test_` |
| `conftest.py` | Shared helpers. `pytest` knows this name. It holds an example bill, a fake model that answers from a script, and a **fixture** (something prepared before each test) that gives every test its own empty folder |

**Why a fake model?** The real one needs minutes. With a scripted one, most tests finish in seconds and always give the same answer. **The price:** the tests passed while the real model could not finish one bill. That is why `evals/` exists.

### `evals/`: the measurements

| File | What it does |
| --- | --- |
| `make_bills.py` | Makes fake bills with planted mistakes, so we know the right answers |
| `run.py` | Checks the same bills in three ways: plain script, model alone, full agent |
| `script.py` | The plain script without AI. If the agent cannot beat it, we do not need the AI |
| `score.py` | Counts caught mistakes and false alarms |
| `search.py` | Measures only the price search |

### `docs/`: the memory

| File | Question it answers |
| --- | --- |
| `PROJECT_GUIDE.md` | What is each file for? (this page) |
| `ARCHITECTURE.md` | What do we build, and what did we decide? |
| `WALKTHROUGH.md` | How was each stage built, and what broke? |
| `SECURITY.md` | Who could hurt us, and what stops them? |
| `RESULTS.md` | What did we measure? Bad results too |
| `RUNBOOK.md` | It is 9 in the evening and something is broken. What do I do? |
| `PROGRESS.md` | Where are we now? |
| `BUILD_GUIDE.md` | The first way of working, where **you** typed the code |
| `pipeline-refused.png` | The picture in the README |

The work order of each stage is in `docs/stages/`: `00-foundation.md`, `01-local-model.md`, `02-agent-loop.md`, `03-tools.md`, `04-sandbox.md`, `05-checks.md`, `06-approval.md`, `07-crash-recovery.md`, `08-tracing.md`, `09-evals.md`, `10-photos.md`, `11-mcp.md`, `12-pipeline.md`, `13-deploy.md`.

**Fourteen stage files are a lot.** They are here because this is a course. A normal project needs a README, and later a page for decisions.

### `.github/` and `.claude/`

| File | What it does |
| --- | --- |
| `.github/workflows/pipeline.yml` | On every push: tests, security scan, installation. GitHub looks for this exact folder |
| `.github/workflows/release.yml` | On a version tag such as `v1.0.0`: test, build, publish. Never used so far |
| `.claude/settings.json` | Starts in plan mode, and locks `tests/` and `private/` for Claude |
| `.claude/skills/stage/SKILL.md` | Your command `/stage 3`. Still from the first way of working: it tells Claude not to write the code |
| `.claude/skills/finish/SKILL.md` | Your command `/finish 3`. Also from then: it quizzes you |
| `.claude/worktrees/` | Not part of the project. A second copy where another Claude session works on its own branch |

A leading dot means "for tools". Many programs hide such files.

### Not on GitHub

| Folder | What is in it | Can you delete it? |
| --- | --- | --- |
| `data/practice/`, `data/test/` | `bills/bill-001.txt` (the bill), `bill-001.received.csv` (what the shop counted), `prices.csv`, `answers.json` | Yes: `uv run python evals/make_bills.py` makes them again |
| `work/` | `offgrid.db` (journal and decisions), saved vectors, results | **No.** Your decisions are in it |
| `private/` | Real bills, later | **No.** Nothing can make them again |
| `.venv/` | A **virtual environment**: packages for this project only, so two projects can use different versions | Yes: `uv sync` |

---

## 4. `pyproject.toml`, line by line

Before this file, a Python project had `setup.py`, `requirements.txt`, `pytest.ini` and more. Now one file is the standard. **TOML** is a simple format: `[name]` starts a section, and `key = value` is a setting.

### Who we are

```toml
[project]
name = "offgrid"
version = "0.1.0"
description = "Finds mistakes in supplier bills with an AI agent that needs no internet"
requires-python = ">=3.11"
dependencies = ["mcp>=2,<3"]
```

| Line | Meaning | I removed it |
| --- | --- | --- |
| `name` | The name in `uv tool install` | Nothing works: "`project.name` field is not set" |
| `version` | 0.1.0 means "not finished" | The same error, for `version` |
| `description` | One sentence for people | Nothing breaks |
| `requires-python` | Refuse a Python that is too old | Nothing broke here, because my Python is new. Someone with an old one gets a strange error instead of a clear one |
| `dependencies` | What a **user** needs | The program still starts. Only the MCP server fails: "No module named 'mcp'" |

`mcp>=2,<3` means any version 2. When the first number changes, old code may break. That happened here: version 2 renamed `FastMCP`.

**Only one dependency?** Yes, but it brings others. A user gets 31 packages, and a developer 40. Everything else we use comes with Python.

### The command

```toml
[project.scripts]
offgrid = "offgrid.cli:main"
```

"When someone types `offgrid`, open `offgrid/cli.py` and run `main`."
**I removed it:** all 49 tests passed, but the command was gone: "program not found". Good example of why the pipeline also *installs* the program.

### Tools for developers

```toml
[dependency-groups]
dev = ["pytest", "ruff", "pillow", "pypdf"]
```

Users never get these. **I removed it:** no `pytest`, no `ruff`, and the program still works.

`pillow` (photos) and `pypdf` (PDFs) are a special case. The program uses them **inside the container**, where the `Dockerfile` installs them. They are here because the tests run without a container.

> **A weak point I found while writing this.** The container has `pypdf` 6.21.4. The tests and the security scan use 7.4.2, from `uv.lock`. So **the version that opens strangers' PDFs is not the version we scan.** Not fixed yet: the two should be the same.

### How to pack it

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/offgrid"]
```

A **wheel** is a zip file that can be installed. **Hatchling** makes it.

- **I removed `[build-system]`:** the `offgrid` command disappeared. An older tool took over, and its wheel had **no `Dockerfile`**, so a user could never build the sandbox. No error said so.
- **I removed `packages`:** nothing changed. Hatchling finds `src/offgrid` by itself. The line is only a clear label.

### Settings for the tests

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src", "."]
```

- `testpaths`: look for tests only here. **I removed it:** the same 97 tests were found.
- `pythonpath`: where Python looks for `offgrid` and `evals`. **I removed it:** nothing broke, because the program is installed too. It has a price: the tests read the *folder*, so they can pass when the *installed* program is broken. That is what happened above, without `[build-system]`.

### Settings for the style check

```toml
[tool.ruff]
line-length = 120

[tool.ruff.lint]
select = ["E", "F", "I", "B", "S", "C90", "SIM", "RET", "ERA"]
mccabe.max-complexity = 10

[tool.ruff.lint.per-file-ignores]
"src/offgrid/model.py" = ["S310"]
"tests/*" = ["S101", "S603", "S607", "S311"]
"evals/*" = ["S311"]
```

**Ruff** reads code without running it.

| Setting | Meaning | I removed it |
| --- | --- | --- |
| `line-length` | Up to 120 letters in a line | 231 complaints: the normal limit is 88 |
| `select` | Which rules: `E` style, `F` unused code, `I` order of imports, `B` likely bugs, `S` security, `C90` too many branches, `SIM` and `RET` needless code, `ERA` old code in comments | 20 complaints from Ruff's own choice of rules |
| `max-complexity` | At most 10 branches in a function | Nothing changed. It writes down the limit we want |
| `per-file-ignores` | Exceptions, each for a reason. Tests may use `assert` (`S101`), for example | 116 complaints |

### The wish and the receipt

| | `pyproject.toml` | `uv.lock` |
| --- | --- | --- |
| Says | "Some version 2 of `mcp`" | "`mcp` 2.4.1, with this fingerprint" |
| Written by | You | `uv` |
| Changes when | You decide | You run `uv add` or `uv lock --upgrade` |
| Goes to GitHub | Yes | **Yes** |

Without the receipt, your laptop and GitHub could use different versions, and "it works on my computer" begins.

**Remember:** six of these settings did nothing visible when I removed them: `description`, `requires-python`, `packages`, `testpaths`, `pythonpath` and `max-complexity`. Some still help, as labels or for other computers. A setting you cannot explain is a good candidate for deletion.

---

## 5. Start a project from an empty folder

**The most common mistake is to start with the folders.** Folders are the result of understanding a problem, not the beginning.

| Step | Do this | In Offgrid |
| --- | --- | --- |
| 1 | **Do the job by hand**, three times | The guide told you to check three bills with a calculator. Did you? If not, do it now |
| 2 | **Write one sentence:** who has which problem? | "Finds mistakes in a shop's supplier bills, with no internet" |
| 3 | **Write what you will not do** | `LATER.md` |
| 4 | **Ask what can go wrong, and how bad it is** | A false accusation is worse than a missed mistake. So a person approves |
| 5 | **Try the riskiest part first**, in one ugly file | **We did this badly.** The real model came after all the code, and then could not finish a bill |
| 6 | **Make the project** (commands below) | `src/`, `tests/`, Git |
| 7 | **Build the thinnest path from start to end** | Stages 0 to 3: read one bill |
| 8 | **Write a test for each promise** | 97 tests, written before the code |
| 9 | **Make it safe, then measure it** | Stages 4 to 9. The measuring is not finished |
| 10 | **Let a robot check it, then give it to one real person** | The robot works. The real person is still missing |

### The commands

I ran these from an empty folder, and they work:

```powershell
mkdir shopcheck; cd shopcheck
git init -b main
uv init --package --author-from none
uv add --dev pytest ruff
uv run shopcheck
```

You get `pyproject.toml`, `README.md`, `.python-version` (which Python to use), `src/shopcheck/__init__.py`, and `uv.lock`.

**Two surprises:**

- Without `--author-from none`, `uv` wrote the name and email address from Git into `pyproject.toml`. On a public project, everybody can read them.
- Without `git init -b main`, the branch was called `master` on this laptop.

**Before your first commit, open `.gitignore`** and add your own secret or large folders, such as `.env`, `data/` and `private/`. Git remembers everything: a file deleted later is still in the history.

Then one small function in `src/shopcheck/checks.py`:

```python
from decimal import Decimal


def too_much(quantity, price, charged):
    return Decimal(charged) - Decimal(quantity) * Decimal(price)
```

Its test in `tests/test_checks.py`:

```python
from decimal import Decimal

from shopcheck.checks import too_much


def test_finds_a_wrong_sum():
    assert too_much("12", "80", "1080") == Decimal(120)
```

And save it:

```powershell
uv run pytest
uv run ruff check .
git add -A; git status
git commit -m "Find a wrong sum"
```

**Read `git status` before every commit.** That is the moment to notice a file that should stay private.

---

## 6. Which files do I need?

**Start with four:** `README.md`, `pyproject.toml`, `.gitignore` and one Python file. Add the next one when something hurts.

| When this hurts | Add this |
| --- | --- |
| "It worked yesterday" | Git, and small commits |
| "I am afraid to change this" | `tests/` |
| "It works on my computer only" | `uv.lock`, and a pipeline |
| "I forgot to run the tests" | `.github/workflows/` |
| "Why did we do it like this?" | A page with decisions |
| "The same settings are in three files" | `config.py` |
| "I cannot tell if the AI got better" | `evals/` |
| "It stopped in the night and I lost everything" | A journal |
| "I do not trust this code or this file" | A sandbox |
| "Every session I explain the same to Claude" | `CLAUDE.md` |

If nothing hurts, do not add it.

### When do I split a Python file?

Ask three questions. One clear yes is enough.

1. **Does it change for another reason?** A new AI model changes `model.py`. A new kind of mistake changes `checks.py`.
2. **Do I want to test it alone?** `checks.py` can be tested without any AI.
3. **Is it more dangerous than the rest?** `sandbox.py` is only 70 lines, so you can check every one.

**A test for the result:** say the file's job in one sentence without "and". `utils.py` and `helpers.py` always fail: they are drawers for things nobody thought about.

**Which file may use which?** Arrows go one way, from the commands down to the facts. If two files need each other, something is in the wrong place. The drawing is in [ARCHITECTURE.md](ARCHITECTURE.md).

---

## 7. How to choose a part

A **component** is any part you pick: a package, a database, a model. Ask six questions, in this order.

1. **What do I need, in one sentence?** Not "a vector database", but "find the right price among 144".
2. **What is the simplest thing that could work?** Often it is already in Python.
3. **What does it cost?** Money, memory, speed, and time to learn.
4. **What does it see?** Private data must not reach a cloud.
5. **Can I explain it?** If it breaks tonight, can I repair it?
6. **How do I leave it?** If only one file knows about it, leaving is easy.

Two answers look good? **Measure them**, or take the simpler one. Then write down what would change your mind.

### A real example: finding the right price

- **Need:** "Noo Sabun" on a bill must find "Noor Soap" among 144 prices.
- **Simplest idea:** compare the spelling. No AI.
- **Second idea:** compare the meaning, with a small local model.
- **The first design:** use both. Two opinions must be better than one.

Then we measured how often the right price was in the first three:

| Way | Right, of 144 |
| --- | --- |
| Spelling | 126 |
| Both | 139 |
| **Meaning alone** | **144** |

The clever design was worse than one of its halves. We deleted code and got a better result.

**And what does this not prove?** All 144 names are invented. Real bills could change the answer.

---

## 8. Every choice so far, and the alternatives

**Measured** = we compared, and have numbers. **Tested** = we attacked or broke it, and saw the result. **Reasoned** = good arguments, but no proof. Be honest about this in an interview.

### Tools for the project

| We use | Why | Alternatives | They are better when | Proof |
| --- | --- | --- | --- | --- |
| **Python** | You know it, and AI tools support it | TypeScript, Go | You build a web page (TypeScript), or need one small fast program (Go) | Reasoned |
| **uv** | One tool for Python, packages and installing | pip with venv, Poetry, conda | Your team already uses them. conda for heavy science packages | Reasoned |
| **Hatchling** | Packs the `Dockerfile` too, almost no settings | `uv_build` (what `uv init` now picks), setuptools | A new project: take what `uv init` gives you. setuptools for code in C | Tested: the old default left out the `Dockerfile` |
| **`src/` folder** | Program and tests stay clearly apart | The package directly in the main folder | A tiny project | Reasoned |
| **pytest** | A test is a function with `assert` | `unittest`, which comes with Python | You may not install anything | Reasoned |
| **Ruff** | Style, bugs and security in one fast tool | Black, Flake8, isort and Bandit together | You need a rule that only they have | Reasoned |
| **No type checker** | Less to learn at the start | mypy, pyright | Many people, or much more code. A fair next step here | Reasoned |
| **GitHub Actions** | Free for a public project, next to the code | GitLab CI, Jenkins | Your code lives there, or on your own servers | Tested: it refused an attack |

### The AI

| We use | Why | Alternatives | They are better when | Proof |
| --- | --- | --- | --- | --- |
| **A model on the laptop** | Bills are private, no internet, no cost | A cloud model | The data may leave. It is much faster and more able | Reasoned |
| **Ollama** | One installation, a simple web address | llama.cpp directly, LM Studio, vLLM | vLLM: many users and a graphics card | Reasoned |
| **`qwen3.5:4b`** | Fits in 16 GB, reads photos, calls tools | The 9B, other small models | You have a graphics card | Speed measured: 2.7 tokens a second. **Never compared with another model** |
| **Our own loop** | About 20 lines, every one explained | LangChain, LangGraph, an agent SDK | Many agents, or a team that knows one | Reasoned. Note 1 in `ARCHITECTURE.md` |
| **`urllib`** | Comes with Python, one address to call | `httpx`, `requests`, the `ollama` package | Streaming, many calls at once | Tested: a proxy leaked bills until we closed it |
| **Search by meaning** | See [part 7](#7-how-to-choose-a-part) | Spelling, both, all prices in the prompt | Spelling: exact codes instead of names | **Measured** |
| **A plain list of vectors** | 144 prices need no more | FAISS, Chroma, pgvector | About 100,000 prices | Reasoned |
| **Checks in plain code** | One right answer, no tricks | A second model as a judge | There is no exact answer, such as "is this letter polite?" | Tested: a perfect reader gave 58 of 58, with no false alarms |

### Safety and data

| We use | Why | Alternatives | They are better when | Proof |
| --- | --- | --- | --- | --- |
| **Docker sandbox** | Free, runs here, no network inside | A list of banned words, gVisor, a virtual machine | Strangers send code directly: gVisor or a virtual machine. A banned list: never | Tested with real attacks |
| **SQLite** | One file, saves all or nothing | JSON files, PostgreSQL | Many users at the same time: PostgreSQL | Tested: power cut after each save |
| **`Decimal`** | Exact: 0.1 + 0.2 is 0.3 | `float`, whole paisas as `int` | Whole paisas are just as good. `float` for science, never for money | Tested |
| **CSV for prices** | A shop can edit it in Excel | JSON, a database, an Excel file | Data with parts inside parts: JSON | Reasoned |
| **JSON for messages** | The model and Ollama speak it | YAML, XML | People edit it by hand: YAML or TOML | Reasoned |
| **`@dataclass`** | Short, comes with Python | Pydantic, plain dictionaries | Much data from outside, with many rules: Pydantic | Reasoned |

### How people use it

| We use | Why | Alternatives | They are better when | Proof |
| --- | --- | --- | --- | --- |
| **Commands you type** | Little code, easy to test | A web page, a desktop app | **For a real shop owner, probably.** Few will type commands | Reasoned, and a real weakness |
| **`argparse`** | Comes with Python | Typer, Click | Many commands with many options | Reasoned |
| **MCP** | One standard plug for AI apps | A web API | Ordinary programs want to connect | Reasoned |
| **One plain HTML page** | Nothing to build or update | Astro, Next.js, MkDocs | Many pages, or a blog | Reasoned |

**Count the last column.** Only two choices have measurements. That is normal in a young project, but the choice of the model matters most and was never compared. If someone asks what you would do next, that is a strong answer.

---

## 9. Mistakes beginners make

| Mistake | Better |
| --- | --- |
| Ten empty folders on the first day | One file. Split it when it hurts |
| Copying the structure of a large company | They have 500 people. You have you |
| A package for every small thing | Look in Python first. Each package is code from strangers |
| Trying the AI at the end | Try it on the first day. We learned this the hard way |
| "All tests pass, so it works" | Tests prove what you thought of |
| Passwords or real data in Git | `.gitignore` before the first commit |
| `except Exception: pass` | Catch the exact error, and let the others be loud |
| Changing settings nobody understands | Remove one and look what breaks |

## Checklist for your next project

- [ ] I did the job by hand
- [ ] One sentence says who has which problem
- [ ] I tried the riskiest part first
- [ ] `.gitignore` was ready before the first commit
- [ ] One command installs it, and one runs the tests
- [ ] Every file has one job I can say without "and"
- [ ] For every package, I can name the simpler thing I did not use
- [ ] I know which choices I measured, and which are opinions
- [ ] A robot checks every change
- [ ] A person who is not me has used it

**Try it now:** open `pyproject.toml`, cover this page, and explain each block aloud. Then say what happens without `[project.scripts]`. If you can, you know more than most people who use this file every day.
