# Project guide: what every file is for, and how to start your own

This page answers six questions:

1. [What are all these files, and what is the logic inside?](#3-every-folder-and-file-what-it-does-what-is-inside-and-its-logic)
2. [What is `pyproject.toml`?](#4-pyprojecttoml-line-by-line)
3. [How do I start a project well?](#5-start-a-project-from-an-empty-folder)
4. [How do I know which files and parts I need?](#6-which-files-do-i-need)
5. [What else could we have used?](#8-every-choice-so-far-and-the-alternatives)
6. [What did we do so far, and what was the thinking behind it?](#10-the-story-so-far-and-the-thinking-behind-it)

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
├── src/offgrid/           P   the program: 15 files, a Dockerfile, the page in desk/, bills to try in samples/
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

## 3. Every folder and file: what it does, what is inside, and its logic

**Jump to:** [folders](#every-folder-what-it-does-and-what-it-contains) · [main folder](#in-the-main-folder) · [the program](#srcoffgrid-the-program-and-the-logic-inside-each-file) · [tests](#tests-the-promises-and-what-each-file-checks) · [evals](#evals-the-measurements-and-the-logic-inside) · [docs](#docs-the-memory)

### Every folder: what it does and what it contains

| Folder | What it does | What it contains | How its parts work together |
| --- | --- | --- | --- |
| `src/offgrid/` | Checks bills | 15 Python files, `Dockerfile` | `cli.py` starts everything, the others each do one job |
| `src/offgrid/desk/` | The page a shop owner sees | 1 HTML file, 2 style files, 3 scripts of ours, three.js | `desk.js` asks `server.py` what is known and fills the page, `counter.js` moves the 3D bill, `thinking.js` tells the steps |
| `src/offgrid/samples/` | Lets you try Offgrid without a bill of your own | A price list, and three bills: text, PDF, photo | `offgrid open` without a folder copies the bills to `work/try/bills` |
| `tests/` | Proves the promises | 11 test files, `conftest.py` | `pytest` runs each `test_` function in its own empty folder |
| `evals/` | Measures how good the AI is | 5 Python files | `make_bills.py` plants mistakes, `run.py` checks the bills, `score.py` counts |
| `docs/` | Remembers why | 8 pages, 3 pictures, 14 stage files | You read the page that fits your question |
| `.github/workflows/` | Checks every change | 3 recipes for GitHub's robot | A push starts `pipeline.yml`, a version tag also starts `release.yml`, a merge that changes `site/` starts `pages.yml` |
| `.claude/` | Sets up Claude Code | Settings, 2 commands | Claude reads it when a session starts |
| `site/` | Shows the project to the public | See the table below | `page.js` gives a file to a reader, `bill.js` checks the sums, `thinking.js` shows the steps. Nothing to build |
| `data/` | Bills to practise on | `practice/` (10 bills), `test/` (100 bills) | Each set has bills, prices and the right answers |
| `work/` | Remembers what happened | The database, the letter, saved vectors | The program makes and fills it |
| `private/` | Will hold real bills | Nothing yet | Only you may open it |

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

### `src/offgrid/`: the program, and the logic inside each file

`src` means **source**: what people write, before anything is built.

**One bill as the example.** This is a real practice bill, `data/practice/bills/bill-001.txt`, shortened:

```text
Bill no: 21719
Sitara Black Tea 190 g
    Qty: 11   Rate: 340/-   Rs 3,840/-
Noor Red Lentils 500 g
    Qty: 48   Rate: 315/-   Rs 15,120/-
TOTAL  63,020
```

It has two planted mistakes. Line 1: 11 x 340 is **3,740**, not 3,840. Line 2: 48 were billed, but the shop counted **46**. Below you can follow what each file does with it.

```text
cli.py ─> inbox.py ─> loop.py <─> model.py          (the AI reads)
                        │
                     tools.py ─> prices.py, sandbox.py
                        │
                     journal.py                     (every step is saved)
                        v
                     checks.py ─> approval.py       (code decides, you approve)
```

---

#### `case.py`: the facts about one bill

**What it does:** gives all other files the same shapes for a bill, and exact numbers.

**What it contains**

| Name | What it is |
| --- | --- |
| `money(value)` | Turns `"1,755"` or `1200.0` into an exact number: `1755`, `1200` |
| `plain(text)` | Turns `"Noor   SOAP"` into `"noor soap"`, to compare names |
| `Bill` | What came in: the text, what the shop counted, and if it was a photo |
| `Line` | One row: name, quantity, unit price, line total |
| `Case` | Everything we know so far: lines, prices offered, prices chosen, special totals, `done` |

**The logic:** a `Case` starts empty, and the tools fill it step by step. `as_dict` turns it into something we can save, and `restore` puts it back after a crash.

**Example:** after the AI has read `bill-001`, `case.lines[0]` is `Line("Sitara Black Tea 190 g", 11, 340, 3840)`.

#### `config.py`: all settings, and the first lock

**What it does:** keeps every setting in one place, and refuses to send bills to another computer.

**What it contains:** the address of Ollama, the model names, the limits (12 steps, 45 seconds in the sandbox, 2 MB of output), the `work` folder, and `check_private()`.

**The logic of `check_private`**

1. Take the computer's name out of the address.
2. Is it `127.0.0.1`, `localhost` or `::1`? These all mean "this computer". If not, stop the program.
3. Does the model's name end in `cloud`? Such a model runs on Ollama's servers. Stop too.

#### `model.py`: talking to the AI

**What it does:** the only file that sends anything to Ollama.

**What it contains**

| Name | What it does |
| --- | --- |
| `DIRECT` | A connection that ignores proxy settings |
| `ask` | Sends one web request, and turns technical errors into a `ModelError` with clear words |
| `Ollama.chat` | Sends the conversation, and returns the AI's next message in a `Reply`, with token counts and seconds |
| `Ollama.embed` | Turns names into lists of numbers, for the price search |
| `Ollama.read_photo` | Asks the AI to copy the words from a photo |

**The logic of `chat`:** put the conversation, the tool list and the settings together, send them, start a stopwatch, wait, return the answer. Temperature 0 and a fixed seed make the answers as repeatable as possible.

#### `loop.py`: the heart of the agent

**What it does:** lets the AI work step by step until the bill is finished. **This loop is what makes it an agent.** Without it, the AI answers once and stops.

**What it contains:** `RULES` (the instructions to the AI), `opening` (the first two messages), `work` (the loop).

**The logic of `work`**

1. Is the case done? Then stop.
2. Has the AI already answered 12 times? Then stop. The bill becomes `NOT FINISHED`.
3. Send the whole conversation to the AI, and save its answer.
4. The answer names a tool, such as `save_lines`. Run it.
5. No tool in the answer, only talk? Tell it: "Call a tool."
6. Add the result to the conversation, save it, and go back to 1.

**Why the whole conversation each time?** The model remembers nothing between two questions.

#### `prices.py`: finding the agreed price

**What it does:** "Zai Tel 1L" on the bill must find "Zaiqa Cooking Oil 1 L" on the price list.

**What it contains**

| Name | What it does |
| --- | --- |
| `Price`, `load` | One agreed price, and reading the CSV file |
| `closeness` | How near two meanings are, as one number. 1 is the same |
| `by_meaning` | Sorts prices by that number |
| `pieces`, `by_spelling` | Sorts by shared groups of three letters. Now used only by the plain script and the measurement |
| `PriceList` | The whole list. `scored` gives the best three with their numbers, `search` the same without them |

**The logic of `search`**

1. The embedding model has turned every price name into a list of numbers. They are kept on disk, because this is slow.
2. Turn the names on the bill into numbers too.
3. Compare: similar meanings have similar numbers.
4. Return the best three for each line.

**Example of why meaning is needed:** for "Saf Daal Masoor 500g", spelling puts *Safa Washing Powder* first. *Daal masoor* means red lentils, and no letter comparison can know that.

#### `tools.py`: the only things the AI may do

**What it does:** offers four tools, and checks every request. The AI cannot do anything else.

**What it contains:** `SPECS` (the description of each tool, which the AI reads), `ToolError`, and the class `Tools`:

| Tool | The AI sends | The code checks | The AI gets back |
| --- | --- | --- | --- |
| `save_lines` | Bill number, lines, total | Is everything on the bill? Do the lines add up? | Three possible prices for each line |
| `choose_prices` | One price id for each line, or `null` | Was this id offered for this line? | The special terms, if there are any |
| `calculate` | Python code for special terms | Runs in the sandbox. Is the result above 0, and not above the full price? | The fair total |
| `finish` | Nothing | Is anything still open? | "Done." |

**The logic around them:** `use` receives the request, refuses unknown tools, runs the right one, and turns a mistake into a sentence the AI can read. `next_step` looks at the case and says what is missing, so nearly every answer ends with "Next: ...". `lines_with_terms` finds the lines that still need `calculate`.

**Example:** the AI chooses `P999`. It gets: `error: line 1: choose from P103, P104, P055 or null. Next: choose_prices.` It can then try again.

#### `sandbox.py`: the locked room

**What it does:** runs code that nobody trusts, in a Docker container that is thrown away afterwards.

**What it contains:** `LOCKS` (no internet, no writing, no special powers, little memory and more), `command` (builds the `docker` command), `run` (runs it), `SandboxError`.

**The logic of `run`**

1. Give the container a random name.
2. Start it with all locks, and hand in the data.
3. Read what it prints, but never more than 2 MB.
4. Longer than 45 seconds, or too much printed? Kill it.
5. The code failed? First ask if Docker itself is working. If not, stop everything. If yes, the code was wrong, and the error goes back.
6. Otherwise return what was printed.

**Three things use it:** the AI's sums, PDFs and photos.

#### `checks.py`: the judge, without AI

**What it does:** finds the mistakes with ordinary arithmetic.

**What it contains**

| Name | What it does |
| --- | --- |
| `Finding` | One problem: bill, line, kind, charged, expected, why |
| `numbers_in`, `misread` | Is everything the AI "read" really written on the bill? |
| `check_line` | Compares one line with its agreed price |
| `findings` | Checks the whole bill |
| `repeated_bills` | Was the same bill number sent twice? |

**The logic of `findings`, for each line**

1. No agreed price? `unknown_item`: a question for you, not an accusation.
2. Unit price above the agreed price? `wrong_price`.
3. Special terms not applied? `wrong_price`.
4. Total above quantity x price? `wrong_sum`.
5. The same item and quantity as an earlier line? `billed_twice`.
6. Fewer arrived than billed? `not_delivered`.

Then for the whole bill: is the total more than its lines? `wrong_sum`, line 0.

**Example, really run on `bill-001`** (with the lines typed in by me, not read by the AI):

```text
line 1  wrong_sum      charged 3840   should be 3740    11 x 340 is 3740
line 2  not_delivered  charged 15120  should be 14490   billed 48, received 46
```

> **A hole I found while writing this, now closed.** `misread` used to ask only "is this number somewhere on the bill?". Reading 12 instead of 11 on line 1 passed, because 12 stands on another line, and the mistake was hidden. Now `places` finds the rows that belong to each item, and the number must stand there.

#### `approval.py`: a person decides

**What it does:** keeps the waiting list, records your yes or no, and writes the letter.

**What it contains**

| Name | What it does |
| --- | --- |
| `propose` | Puts a finding on the list. The same finding is never added twice |
| `waiting` | Shows what you have not judged yet, each with a **digest** (a fingerprint of its text) |
| `decide` | Saves your answer |
| `report` | Writes the letter, only from findings you approved |

**The logic of `decide`**

1. Set the state to approved or rejected, but only if it is still waiting.
2. Nothing changed? Then it was already decided. Refuse.
3. Does the fingerprint match what you saw? If not, refuse and undo everything.

So you approve exact words, and nobody can change them behind you.

#### `journal.py`: surviving a power cut

**What it does:** writes every step to disk before the next one begins.

**What it contains:** two tables (`steps`, `findings`), `connect` (opens the SQLite file), `run_id`, and the class `Journal` with `save` and `load`.

**The logic**

1. `run_id` makes a fingerprint of the bill, prices, instructions and model. Same input, same id.
2. `save` writes the new messages and the whole case together: both or neither.
3. After a crash, you run the same command. The id is the same, so `load` finds the old steps, and the work goes on.
4. Change a price, and the id is new. Old answers are never reused by mistake.

#### `trace.py`: seeing what happened

**What it does:** shows one run, step by step, with the time. It only reads, so it can break nothing.

**What it contains:** `describe` (one message in one line), `timeline` (the whole run, for the command) and `steps` (the whole run, for the page).

**The logic:** read the saved steps in order, print one line for each message, add the seconds and tokens after each AI step, and end with the total time.

#### `inbox.py`: opening the bills

**What it does:** turns a text file, PDF or photo into a `Bill`.

**What it contains:** `READ_PDF` and `CLEAN_PHOTO` (two small programs that run *inside* the sandbox), `read_text`, `read_received`, `open_bill`, `load`, and `put` (saves a file that came through the page).

**The logic of `read_text`**

1. A `.txt` file? Just read it.
2. Seen this exact file before? Use the text we kept, because reading a photo is slow.
3. A PDF? Take the text out, in the sandbox.
4. A photo? Turn and shrink it in the sandbox, which also removes hidden details such as the location. Then the AI reads it.
5. Keep the text for next time, and return what was kept. (Why not the first text? See story 9.)

**The logic of `put`:** a stranger chose the name of this file. So keep only letters, digits, spaces, `-` and `_`. Accept five kinds of file. Never write over a bill: add a number. It only saves. Opening is the sandbox's job.

`read_received` reads what the shop counted, from `bill-001.received.csv`. `load` goes through the whole folder. A broken file is reported, and the others go on.

#### `mcp_server.py`: a door for other AI apps

**What it does:** another AI app, such as Claude Code, can ask questions. It can change nothing.

**What it contains:** `search_prices` ("what is the agreed price for this?") and `waiting_findings` ("what is waiting for a person?").

**The logic:** check that the model is on this computer, start, and answer the two questions with functions from `prices.py` and `approval.py`.

#### `server.py`: the page's other half

**What it does:** a small web server that only this computer can reach. It gives the page what is known, and takes your decisions.

**What it contains:** `FILES` (the only files it gives out), `POLICY` (orders to the browser: run nothing from outside), `Desk` (the bills and the one running check), `Handler` (answers each request), `serve` (starts it all).

**The logic of one request**

1. Is it one of eight page files? Send it. There is nothing private in them.
2. Everything else needs the secret key and the right address. If not: refused.
3. `/api/state`: read the journal, and send the bills, the problems and the letter.
4. `/api/add`: at most 25 MB, then `inbox.put` saves it.
5. `/api/check`: check one bill or all in a second worker, but never two checks at once.
6. `/api/story`: every step of one bill, how near each product was, and the sums. The function `explain` collects them.
7. `/api/decide`: call `approval.decide`, with the fingerprint of what you saw.

#### `desk/`: the page itself

| File | What it does | The logic |
| --- | --- | --- |
| `index.html` | The parts of the page: top bar, bill, list, decision, letter | Only structure, no rules |
| `desk.css` | Colours, sizes, the phone layout | Under 860 pixels, the parts stand below each other |
| `desk.js` | Asks the server, fills the page, sends your decision | While a check runs, it asks every 3 seconds. Bill text is added only as text, never as code |
| `thinking.js`, `thinking.css` | **What it did**: each step in plain words, with the scores as bars | `parts` turns the saved steps into sentences, `draw` shows them, `play` shows them one by one. Also used by the public page |
| `counter.js` | The 3D counter: paper, ring, stamp, spike | Prints the bill on a sheet, moves it, and stops drawing when nothing moves |
| `three.module.js`, `three.core.js` | three.js 0.188.0, a library for 3D. Not ours, not changed | `three.LICENSE` allows us to include it |

#### `cli.py`: the commands you type

**What it does:** connects all the other files. **CLI** means command line interface.

| You type | What happens inside |
| --- | --- |
| `offgrid doctor --fix` | Asks Ollama and Docker what is missing, and installs it |
| `offgrid check FOLDER --prices FILE` | Opens the bills, lets the AI work, runs the checks, prints every match, fills the waiting list |
| `offgrid open` | Opens the page with three sample bills. Its decisions stay in `work/try` |
| `offgrid open FOLDER --prices FILE` | Opens the page with your own bills |
| `offgrid watch BILL --prices FILE` | The same for one bill, showing every step. It is not saved, so it cannot continue after a stop |
| `offgrid review` | Shows each problem, asks y or n, writes `work/report.md` |
| `offgrid trace RUN` | Shows what happened in one run |
| `offgrid speed` | Measures tokens a second |

**The logic of `main`:** read what you typed, run `check_private`, then call the right function. **The most important helper is `check_bill`:** make an empty case, look in the journal for earlier steps (`recall`), and start the loop. `check_folder` does this for all bills, for `check` and for the page. `matches` prints each line beside the price it was compared with, because a wrong match gives no other sign. `missing` finds out what `doctor` must install.

#### `Dockerfile` and `__init__.py`

**`Dockerfile`** is the recipe for the container, in four steps: start with a small Python, install `pypdf` and `pillow`, make a user without power, work in `/tmp`. It lies beside the program, so `offgrid doctor --fix` can build it on any computer.

**`__init__.py`** is empty. It says "this folder is a **package**" (code you can import). I removed each one to see what it does:

| Removed from | What happened |
| --- | --- |
| `src/offgrid/` | Everything still worked. Modern Python accepts a folder without it |
| `evals/` | The same |
| `tests/` | **Four test files broke.** They write `from .conftest import ...`, and the dot needs a real package |

---

### `tests/`: the promises, and what each file checks

**The logic of every test is the same:** prepare something small, do one thing, and compare the result with what we expect.

| File | What it proves | One example |
| --- | --- | --- |
| `conftest.py` | Nothing. It prepares things for the others: an example bill, prices, an empty work folder, a fake AI | `ScriptedModel` gives prepared answers |
| `test_01_model.py` | The conversation goes to Ollama correctly, and other computers are refused | A cloud model is refused |
| `test_02_loop.py` | The loop runs tools, nudges, and stops | It stops when the steps run out |
| `test_03_tools.py` | Prices are found, and the AI's mistakes come back as words | Only offered prices can be chosen |
| `test_04_sandbox.py` | Every lock is on, and attacks fail in real Docker | Endless code is stopped and removed |
| `test_05_checks.py` | Every kind of mistake is found, and a fair bill has none | Goods that never arrived |
| `test_06_approval.py` | Only approved findings reach the letter | A decision is final |
| `test_07_crash.py` | A power cut loses nothing | The power is cut after each of 8 saves |
| `test_08_trace.py` | The timeline shows each step and the time | An unknown run is empty |
| `test_09_evals.py` | The score is counted correctly | One line reported twice counts once |
| `test_10_files.py` | PDFs and photos are read, only in the sandbox | A slow photo is read only once |
| `test_11_mcp.py` | Two questions work, and neither can approve | The waiting list is shown |

**Why a fake AI?** The real one needs minutes. With prepared answers, most tests finish in seconds and always give the same result. **The price:** the tests passed while the real AI could not finish one bill. That is why `evals/` exists.

### `evals/`: the measurements, and the logic inside

| File | What it contains | The logic |
| --- | --- | --- |
| `make_bills.py` | Brands, goods, special terms, attack texts, six ways to print a bill | `make_prices` invents a price list, `make_line` picks goods, `fair_total` knows the right sum, `plant` adds a mistake, `write_bill` prints it, and `make_set` does all this for a whole set and writes `answers.json` |
| `run.py` | Three ways: `plain_script`, `alone`, `harness` | Check the same bills in the chosen way, save after each bill, then compare with `answers.json` |
| `script.py` | Four patterns for four known bill layouts | Read with patterns, match by spelling, use the same `checks.py`. If the agent cannot beat this, we do not need the AI |
| `score.py` | `score`, `likely_range` | Reported and planted is **caught**. Reported but not planted is a **false alarm**. The range says how sure we can be with so few bills |
| `train_digits.py` | Trains the digit network of the public page | 60,000 MNIST digits, each bent a little differently in every round, plus drawn letters as "not a digit". Writes `site/digits-network.js` |
| `draw_receipts.py` | Eight kinds of difficult receipt photos with known answers | `content` invents a bill, `written` writes it, `photographed` adds shadow, blur and a turn. Uses only MNIST *test* digits |
| `page.mjs` | Tests the real page with these photos | Opens three browsers without a window, reads every photo, and counts with and without the network |
| `search.py` | One measurement | For 144 shortened names: is the right price among the first three? |

**Why a random generator gives the same bills every time:** it starts from a fixed **seed** (a start number). Practice uses 1, and test uses 2.

### `site/`: the public page

| File | What it does | The logic |
| --- | --- | --- |
| `index.html` | The text, the drawings, and the rule "connect to no other website" | The drawings are **SVG**: shapes written as text, sharp at every size |
| `page.css` | Colours, sizes, the phone layout | On a phone, the item's name gets its own row |
| `page.js` | Takes a file, picks the right reader, fills the table, draws the red ring | `open` reads, `fill` makes the table, `judge` shows the result again after every correction, `ask` shows a close-up of a doubtful row |
| `bill.js` | Finds the lines and checks the sums. Knows nothing about the page, so it can be tested alone | `read`: of three numbers, which two multiplied come nearest to the third? `judge`: sums, total, same line twice. For photos, `readTwice` compares two readings and lets the sums choose |
| `digits.js` | Finds single digits in a row and asks the network | `pieces` finds ink that hangs together, `centred` makes a 28 x 28 picture as in MNIST, `chances` is the network, `cut` separates two digits that touch |
| `digits-network.js` | The trained network: 64,571 small numbers (*weights*) | Made by `evals/train_digits.py`. Never edit it by hand |
| `readers/` | Tesseract.js (photos) and pdf.js (PDFs), with their licences. Not ours, not changed | Loaded only when somebody adds a file. After that they work without internet |
| `samples/` | A printed receipt, a handwritten one and a PDF to try, each with one mistake | Invented names |
| `runs.js` | Two real checks by the installed program, recorded on 27 December | Played by `thinking.js` |
| `thinking.js`, `thinking.css` | Copies from `src/offgrid/desk/` | A test compares them with the originals |

To see it as a website: `uv run python -m http.server -d site`, then open `http://localhost:8000`.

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
| `pipeline-refused.png`, `desk.png`, `steps.png` | The pictures in the README |

**The 14 files in `docs/stages/`** all have the same shape: what you have at the end, the idea, the steps, "done when", and interview questions.

| File | At the end of the stage you have |
| --- | --- |
| `00-foundation.md` | A working laptop, and the plan in your head |
| `01-local-model.md` | A function that talks to the AI, and refuses other computers |
| `02-agent-loop.md` | The loop |
| `03-tools.md` | Price search and tools |
| `04-sandbox.md` | The locked room |
| `05-checks.md` | The arithmetic |
| `06-approval.md` | Your yes or no |
| `07-crash-recovery.md` | Work that survives a power cut |
| `08-tracing.md` | A view of every step |
| `09-evals.md` | A number you can defend |
| `10-photos.md` | PDFs and photos as text |
| `11-mcp.md` | A door for other AI apps |
| `12-pipeline.md` | The robot that checks every change |
| `13-deploy.md` | A release, a page, and a real user |

**Fourteen stage files are a lot.** They are here because this is a course. A normal project needs a README, and later a page for decisions.

### `.github/` and `.claude/`

| File | What it does |
| --- | --- |
| `.github/workflows/pipeline.yml` | Runs on every push, as three jobs side by side. **test:** style check, build the container, run all tests. **scan:** look for secrets in every old commit, for known holes in packages, and for unsafe settings in the workflows. **install:** build the program and install it like a stranger would |
| `.github/workflows/pages.yml` | Puts `site/` online after a merge into `build-offgrid`. May write pages, and nothing else |
| `.github/workflows/release.yml` | Runs on a version tag such as `v1.0.0`: test again, build the wheel, publish it on GitHub. Never used so far |
| `.claude/settings.json` | Starts in plan mode, and locks `tests/` and `private/` for Claude |
| `.claude/skills/stage/SKILL.md` | Your command `/stage 3`. Still from the first way of working: it tells Claude not to write the code |
| `.claude/skills/finish/SKILL.md` | Your command `/finish 3`. Also from then: it quizzes you |
| `.claude/worktrees/` | Not part of the project. A second copy where another Claude session works on its own branch |

A leading dot means "for tools". Many programs hide such files.

### Not on GitHub

| Folder | What is in it | Can you delete it? |
| --- | --- | --- |
| `data/practice/`, `data/test/` | `bills/bill-001.txt` (the bill), `bill-001.received.csv` (what the shop counted), `prices.csv`, `answers.json` | Yes: `uv run python evals/make_bills.py` makes them again |
| `work/` | `offgrid.db` (journal and decisions), saved vectors, results, and two helpers for the long run ([part 10](#8-waiting-for-memory-28-december)) | **No.** Your decisions are in it |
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

> **A weak point I found while writing this, now closed.** The container had `pypdf` 6.21.4, while the tests and the security scan used 7.4.2. So the version that opened strangers' PDFs was not the version we scanned. Both are 7.4.2 now.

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
| **A page on this laptop, and commands** | A shop owner sees the bill and presses a button. Commands stay for testing | A website, a desktop app | A website: many shops, and data that may leave. A desktop app: when a browser is not allowed | Tested against attacks. Not yet with a shop owner |
| **three.js, plain JavaScript** | Shows where the mistake is, works offline, nothing to build | React, flat pictures | React: many pages and people. Flat pictures: very old computers | Tested: draws nothing while idle |
| **Showing the steps from the journal** | They are facts, and they were saved already | The AI's private thinking, or its words as they arrive | A fast computer. Thinking costs minutes a step here | Tested with a scripted reader and two real recordings |
| **`argparse`** | Comes with Python | Typer, Click | Many commands with many options | Reasoned |
| **MCP** | One standard plug for AI apps | A web API | Ordinary programs want to connect | Reasoned |
| **Reading a visitor's bill in their browser** (Tesseract.js, pdf.js) | The bill never leaves, nothing to pay | Upload to a server, a paid reading service | Very untidy handwriting, if people agree to send it | Measured: 18 of 24 rows with real digits, 8 of 22 with joined writing. A person types the rest |
| **One plain HTML page that plays recorded checks** | Nothing to build or update, no visitor's bill to protect | Astro, Next.js, MkDocs | Many pages, or a blog | Reasoned |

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

## 10. The story so far, and the thinking behind it

This part grows. Every piece of work gets the same five lines: the **situation**, the **intuition** (an everyday comparison), **what I did**, **what happened**, and the **lesson**. The newest is at the end.

### The map: where each piece fits

```text
make it work          make it safe             prove it              ship it
model, loop,    ->    sandbox, checks,   ->    crash test,     ->    photos, pipeline,
tools                 approval                 trace, evals          the page
 done                  done                     HALF DONE              done, not released
```

**Why this order?** You cannot make something safe before it exists. You should not measure it before it is safe. And you should not give it to people before you measured it. We are now paying for one shortcut: the measuring is late, because the model needs more memory than the laptop has free.

### 1. The agent itself (27 December)

- **Situation:** a small AI is good at reading messy text and bad at sums. It can also be tricked by words on a bill.
- **Intuition:** a new helper in the shop who reads quickly but cannot be trusted with money. You let them copy the bill. The calculator checks the sums, and you sign.
- **What I did:** the loop, four tools, a locked room for the AI's code, the checks, the waiting list, and a journal.
- **What happened:** all 97 tests passed, and then the real AI could not finish one single bill. It wrote the word `"null"` where it meant "nothing", 11 times in a row.
- **Lesson:** tests check what you imagined. Reality does things you did not imagine. Try the real thing early.

### 2. Teaching a small AI one sum (27 December)

- **Situation:** for "1 free with every 10", the AI has to write a small sum. I gave it an example with numbers.
- **Intuition:** give a student a solved example, and a weak student copies the *answer*, not the *method*.
- **What I did:** I replaced the numbers with letters, such as "G free with every N".
- **What happened:** with numbers it scored 8 of 8, but two were luck. On harder ones, 3 of 6. With letters, 5 of 6.
- **Lesson:** a copied number is a quiet mistake. A copied letter is a loud error, and the AI can repair it. **Design so that mistakes are loud.**

### 3. The perfect reader (27 December)

- **Situation:** a run with the real AI takes hours. When a result is wrong, is it the AI or our code?
- **Intuition:** a lamp does not work. First try the socket with a lamp you know is good.
- **What I did:** a script that reads every bill perfectly, in place of the AI.
- **What happened:** 58 of 58 mistakes caught, twice, with no false alarms. So our code is fine, and every miss from now on comes from the AI's reading. With one wrong product on each bill, 16 honest lines were accused.
- **Lesson:** replace one part with a perfect one, and you know where the fault is. It also showed the real weak point: **matching the product**, not the arithmetic.

### 4. The robot at the gate (27 and 28 December)

- **Situation:** one careless change could remove a lock, and nobody would notice.
- **Intuition:** a smoke alarm. You do not trust it because it hangs there. You hold smoke under it.
- **What I did:** a pipeline with three jobs. Then I attacked it: a pull request that removed the internet lock.
- **What happened:** refused in 30 seconds. But GitHub would still have *allowed* the merge. So I protected the branch. On the next change, I saw GitHub say `BLOCKED` while the jobs ran, and `CLEAN` after.
- **Lesson:** a warning is not a lock. Test the lock by trying to break in.

**The Git words in this step:**

| Word | Meaning | Comparison |
| --- | --- | --- |
| Commit | A saved step with a message | A photo in an album |
| Branch | Your own line of work | A copy of the notebook to write in |
| Push | Send your commits to GitHub | Posting the photos |
| Pull request | "Please take my changes" | Handing in homework |
| Merge | The changes become part of the main work | The homework goes into the book |

### 5. Taking things away to understand them (28 December)

- **Situation:** you asked what every file and every line of `pyproject.toml` is for.
- **Intuition:** you want to know which cable does what? Pull one out, and see what goes dark.
- **What I did:** I removed settings and files one at a time, in a copy.
- **What happened:** six settings did nothing visible. And without `[project.scripts]`, all the tests I ran still passed, but the command was gone.
- **Lesson:** "it is always there" is not a reason. This is the fastest way to learn any project you did not write.

### 6. Three holes, found by explaining (28 December)

- **Situation:** while writing an example for this guide, I ran a real bill through the code by hand.
- **Intuition:** explain your work to a friend, and you hear your own mistake halfway through the sentence.
- **What I did:** I closed three holes.

| Hole | Think of it as |
| --- | --- |
| A number only had to be *somewhere* on the bill | Checking that a key exists, not that it fits this door |
| A huge number crashed the program, again at every start | A page in the diary that makes you faint each time you open it |
| The sandbox used another `pypdf` than the one we scan | Testing the brakes of a different car |

- **What happened:** my first repair of the second hole was wrong too. A huge *negative* number still crashed it. My own test caught it.
- **Lesson:** after every repair, attack the repair.

### 7. The page (28 December)

- **Situation:** everything worked, for people who type commands. A shop owner does not.
- **Intuition:** a shop counter. A bill lies on it, you circle the wrong row in red, stamp it, and put it on the spike. **People already know how to use a counter**, so the page needs no lesson.
- **What I did:** a small server that only this laptop can reach, and one page with a 3D bill.
- **Why 3D, and not only a table?** It answers one question at a glance: *where* on the paper is the mistake? The table below answers the second one: was it matched with the right product? If you remove the 3D, everything still works (**Show as text**).
- **What happened:** the page made an old mistake visible. The AI had matched sugar with rice. Now it says so in red.
- **Lesson:** motion must mean something. Ring = look here. Stamp = decided. Spike = finished. Nothing else moves, so the processor is free for the AI.

**The surprising danger:** the page is only on your laptop, so is it safe? No. Every website you have open in the same browser can knock at its door. So each start has a new secret key, like a hotel card that works for one stay.

### 8. Waiting for memory (28 December)

- **Situation:** 8 practice bills and the exam are left. The AI needs 5.5 GB of free memory. While I write this, 0.6 GB is free, because the browser uses 10.8 GB.
- **Intuition:** a kitchen table. The AI is a big pot. If the table is full of other things, pushing the pot onto it makes everything fall.
- **What I did:** two small helpers in `work/`. They stay on this laptop and are not part of the program.

| File | What it does | The logic |
| --- | --- | --- |
| `work/practice.cmd` | You double-click it | Wait for Docker, renew the sandbox, then start the guard. If a step fails, it stops and says so |
| `work/guard.py` | Looks after the long run | Wait until 5.5 GB is free, then start. Below 0.6 GB for half a minute: stop the run, empty the memory, wait, go on. Keep the laptop awake meanwhile |

- **Why can it stop at any moment?** The journal. Every finished step is on disk, so a stop costs one step, not one night. We built that for power cuts, and now it solves another problem too.
- **What happened:** three earlier runs were stopped by low memory. The new file is tested only up to "waiting for Docker".
- **Lesson:** do not fight the machine. Make the work able to pause.

### 9. Your own bill, and every step in the open (28 December)

- **Situation:** you could look at results, but not put in a photo or PDF. And you had to believe the answer without seeing how it was found.
- **Intuition:** a maths exam. The teacher does not only want "3,480". **Show your working**, then a mistake can be found, also by somebody else.
- **What I did:**

| Part | What you can do | Where |
| --- | --- | --- |
| **Add a bill** | Choose a photo, PDF or text file, or drop it on the page. Then **Check this bill**. As often as you like | `desk.js`, `put` in `inbox.py` |
| **Sample bills** | `offgrid open`, without a folder. Three bills, each with one mistake: a high price, a wrong sum, an item billed twice | `samples/` |
| **What it is doing** | Watch each step while it happens, with the seconds. Later, play it again | `thinking.js`, `trace.steps`, `explain` |
| **Public page** | Play two real checks from 27 December, and change numbers to try the sums | `site/` |

**How it matches, in one example.** The bill says "Noo Atta 5kg":

```text
Noor Wheat Flour 5 kg      76%   <- the AI chose this. Atta is wheat flour
Noor Sugar 5 kg            74%
Noor Basmati Rice 5 kg     74%
```

The percent is how near the two *meanings* are, not how sure the AI is. Even sugar got 74% for flour, so **the distance to the second place says more than the number itself**.

- **Is this the AI's thinking?** No, and the page says so. Private thinking is switched off, because it costs minutes for each step here. You see what the AI **did** and what the code **answered**. For trust this is even better: a model can tell a nice story about its reasons, but the journal cannot.
- **Why did the public page not check your bill?** I thought it would have to leave your computer. So it only played recordings. Story 10 shows a better answer, found the same day.
- **What happened:**
  - **The scores explained an old mistake.** "Saf Cheeni" (sugar) became rice. The three offers had 78.8%, 78.3% and 78.1%. That is a coin toss, and nobody could see it. Now the page writes "Close call" when first and second are less than 1 point apart. That limit is my opinion. It is not measured.
  - **I found a bug in my own old code.** Some PDFs have a hidden sign at the end of a row (`\r`). The first reading had it, the saved copy did not. Other text gives another run id, so a finished check looked as if it had never happened. The page showed no steps, I thought my new page was broken, and the fault was in `inbox.py`.
  - **One odd text file stopped the whole page.** Windows can save text in a way we could not read (UTF-16). Now strange letters become `�` and the other bills go on.
- **What is not tested:** a new check with the real AI through this page, and the photo sample with the real AI. For my tests a script played the AI, because memory was short. The recordings are real.
- **Lesson:** showing the working is not decoration. It found one weakness and one bug on its first day.

### 10. The bill stays, the reader travels (28 December)

- **Situation:** a visitor could only watch. You asked: can they add their own receipt on the landing page?
- **Intuition:** you want a letter translated, but it is private. You can post it to a translator, or **invite the translator to your house**. We send the reader to the visitor. The bill never leaves the house.
- **What I did:**

| Part | How it works |
| --- | --- |
| A photo | Tesseract.js compares shapes with letters. It says how sure it is of each row |
| A PDF | The words are stored inside, so pdf.js only takes them out. Nothing is guessed |
| Finding the lines | "2 280 560": which two numbers multiplied give the third? No supplier layout is needed |
| The sums | Plain code. A red ring marks the row, on the visitor's own photo |
| Drawings | Three pictures for the hybrid: **the AI reads, the code decides, you approve** |

**What "hybrid" means here.** Two kinds of workers, each doing what it is good at. AI is good at untidy words and bad at sums. Code is the opposite. (We also tried a *hybrid search*, meaning plus spelling. It was measured, it was worse, and we removed it. Do not mix up the two in an interview.)

**What costs what:**

| | Public page | Installed program |
| --- | --- | --- |
| Language model | none | a small one on the laptop |
| AI tokens | 0 | about 8,900 for one bill, all on the laptop, so nobody sends you an invoice |
| Internet during a check | none, after the readers are loaded | none |

- **What happened:** the page first said "No mistake" about a receipt that had one. The reader saw `3` as `B`, and the line was silently left out. Now the page says how many lines it could check.
- **Also:** I wrote "no AI" and had to take it back. The photo reader has a small neural network inside. "No AI tokens" is true, and we can defend it.
- **A test that lied:** "endless printing is stopped early" was green, and it took 45 seconds. The test checked *that* it stops, not *when*. If a name promises "early", the test must hold a clock.
- **Not tested:** a real receipt from a real shop. My photo sample is drawn by a program.
- **Lesson:** "nothing found" and "nothing checked" look the same, unless you say which one it is.

### 11. Handwriting: know when you are not sure (28 December)

- **Situation:** local shops write receipts by hand. The page read 41 of 69 lines right, and wrongly accused the shop on 7 of 18 receipts.
- **Intuition:** a judge with two witnesses. If they disagree, the judge looks for **evidence**. If there is none, the judge does not guess, but asks. A receipt carries its own evidence: quantity x price must be the total.
- **What I did:**

```text
photo ──> reading 1 (as it is)       "2 x 240 = 580"  ┐
      └─> reading 2 (no shadows)     "2 x 290 = 5p0"  ┘──> 2 x 290 = 580 fits. Proved.

                                     "10 x 150 = 1550" ──> does not fit. Whose mistake is it?
                                                            Close-up of the row: "Is this what it says?"
                                                            Yes ──> the shop's mistake. No ──> you correct it.
```

- **What happened:** on receipts I had never seen: 62 of 79 lines right, and no false accusation. The old page accused 8 of 18.
- **The best trap:** the shop's mistake was misread as the *correct* number. So the evidence itself lied. The answer was a second, independent check: the grand total.
- **How I measured honestly:** one half to learn from, one half unseen. The unseen half found a mistake. I repaired it, and then **that half was used up**, so I made a new one. An exam you have seen is practice.
- **What the numbers did not show:** the printed sample stopped working, and all my handwritten tests were green. Always try yesterday's things again.
- **Not tested:** real handwriting. Fonts are tidier than people. **Photograph three real receipts from a local shop and try them:** that is worth more than 100 of mine.
- **Lesson:** it is fine not to know. It is not fine to hide it.

### 12. The doctor's handwriting, and going online (28 December)

- **Situation:** "Have tests for every case, also messy handwriting like a doctor's." My test receipts were all neat fonts.
- **Intuition:** a good assistant who cannot read a word does not invent it and does not throw the paper away. They hold it up and ask: "What does this say?"
- **What I did:** eight kinds of bad photos: faded, neat, messy, doctor, digits of real people, dark and blurred, on its side, and no receipt at all.
- **What happened:** of the rows with digits by real people, the page read **0 of 25**. But it accused nobody and hid nothing. It shows a close-up with empty boxes. In one try I typed ten numbers, and it found the planted 100 rupees at once.
- **Lesson 1:** my first handwriting numbers (62 of 79) looked good because the test was easy. **A good result on an easy test tells you about the test.**
- **Lesson 2:** the new rule broke the printed sample, for the second time. New tests show what you were looking for. Old samples show what you forgot.
- **Online:** `pages.yml` publishes the folder `site/` after a merge. There is no server of mine behind it: GitHub hands out the files, and everything else happens in the visitor's browser.
- **Not tested:** a real receipt from a real shop. This is still the most useful thing you can do.

### 13. "Which handwriting dataset did you train on?" (28 December)

**Until this point: none. I had trained nothing.** (Number 14 changes that.) This is an important question, because three different things are easily mixed up:

| Word | Intuition | In Offgrid |
| --- | --- | --- |
| **Training** | Going to school: millions of small corrections change the network | Done by the makers of the reader, before I downloaded it |
| **Tuning the rules** | Writing the house rules after watching some mistakes | I did this by hand, in `site/bill.js`, looking at my own test receipts |
| **Testing** | The exam: the answers are known, nothing is learned | My drawn receipts, some with MNIST digits |

**Every set of data, and where it is:**

| Data | Used for | Where it is |
| --- | --- | --- |
| **Tesseract's English reader**, a small finished network (3 MB). Its makers say: trained on about 400,000 lines of text in about 4,500 **fonts** | Reads the photos on the page | `site/readers/eng.traineddata.gz`. From the npm package `@tesseract.js-data/eng` 1.0.0, folder `4.0.0_best_int` |
| **54 receipts in handwriting fonts** | 18 to find rules, 36 to test | Drawn by a script in a temporary folder on my laptop. **Not in the project** |
| **96 receipts of eight kinds** | 48 to find rules, 48 to test | The same |
| **MNIST**: single digits written by real people. I used the 10,000 in the npm package `mnist` 1.1.0, and of these at most 400 for each digit | **Only to draw test receipts** (12 of the 96). Never for training | The same |
| **Handwritten sample** | For visitors to try | `site/samples/handwritten.jpg`. Drawn with a font, not by a hand |
| **`qwen3.5:4b`** | Reads bills in the installed program | In Ollama on your computer. Trained by its makers. I did not change it, and never tested it on handwriting |

**So why does it fail on real digits?** The reader went to school with printed letters. For it, a handwriting font is a strange print, but still a print: every 5 looks the same. A person's 5 looks different every time. That is why it read 62 of 79 lines in fonts, and 0 of 25 with real digits.

**Why not train one now?**

| Way | Good | The problem |
| --- | --- | --- |
| Ask the person (**today**) | Works for every handwriting, and never wrong in secret | The person types |
| A small digit network, trained on MNIST | Can be trained on a laptop, and is small | MNIST digits are clean, single and alone. On a receipt they touch, and first somebody must cut the row into digits. That is the hard part |
| Teach Tesseract more (*fine-tuning*: a finished network gets extra lessons) | Reads whole rows | Needs many real handwritten rows with the right answers. I have none |
| A big handwriting model | Best chance on messy rows | A far larger download for each visitor |

**What I would do first:** collect real receipts from local shops, with permission and without names, and write down the right answers. Without them, I could not even measure if training helped. **First the exam, then the school.**

**An honest limit:** the receipts for finding rules and for testing took their digits from the same 400, so some digits may appear in both.

### 14. Now I did train one (28 December)

- **Situation:** the finished reader learned from fonts, and could not read digits written by people. "Make sure you have trained on the datasets."
- **Intuition:** a child learns a 5 by seeing thousands of ugly fives, not by reading a definition. After each wrong guess, the child changes a little. So does the network.
- **The data:** MNIST, 70,000 digits by real people.

```text
60,000 training digits ──> 55,000 to learn from
                       └─>  5,000 kept back, to watch the progress
10,000 test digits ─────> the exam, and the digits on my test receipts. Never used for training.
```

- **Why split them?** If you practise with the exam questions, a good mark means nothing.
- **What I did:** a small network (64,571 numbers, 86 KB). It joined as a **third witness**. The judge, which is the sum, stayed the same.
- **What happened:** 99.03% on single digits. On new receipts with real digits: **from 2 to 18 of 24 rows**. All eight kinds together: from 100 to 130 of 164. No false accusation, and nothing hidden.
- **It also got one thing worse:** faded print, from 19 to 18 of 22. That stays in the table.
- **Lesson 1:** 99% on the simple task became 75% on the real one. The hard part was not the network. It was finding the digits, and knowing when not to believe it.
- **Lesson 2:** a new witness must also be able to be wrong. My first version trusted it too much, and printed receipts got worse.
- **Not tested:** a real receipt from a shop.
- **Say it in an interview:** "I trained a small digit network on MNIST. It is 99% right on single digits, and it raised my receipts with real digits from 2 to 18 of 24 rows. It only proposes: the arithmetic decides, so its mistakes become questions and not accusations."

**Where everything is:**

| What | Where |
| --- | --- |
| The training | `evals/train_digits.py` |
| The trained network | `site/digits-network.js` |
| The code that uses it | `site/digits.js`, and `prove` in `site/bill.js` |
| The test receipts, and the measurement | `evals/draw_receipts.py`, `evals/page.mjs` |
| MNIST itself | Not in the project: 12 MB, and only needed to train again |

### What comes next, and why in this order

1. **The 8 practice bills.** Practice is for learning: we may look at mistakes and change something, **once** more.
2. **The exam, 100 bills, one time.** After that, nothing may be tuned. If you change things after seeing the exam, you measure your memory, not your skill.
3. **Three ways side by side:** plain script, AI alone, the full agent. If the agent does not beat the script, we say so.
4. **A real shop owner tries the page.** Watch, and do not help. Where they stop is the next thing to repair.
5. **Only then version 1.0.** A version number is a promise.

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
