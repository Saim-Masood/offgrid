# Architecture

Read this once before stage 0. Come back when you forget why something is the way it is.

## The problem

A small shop gets supplier bills every week. Some have wrong prices, wrong sums, goods that never came, or a bill that was already paid. Checking them by hand is slow, so most shops do not. The bills are private, and the internet and electricity are not reliable.

**Who suffers if we fail?** The owner pays too much, or accuses an honest supplier. The second is worse. That is why a person always decides.

## What it must do

| Must | How we know |
| --- | --- |
| Find five kinds of mistake: wrong price, wrong sum, billed twice, not delivered, bill sent again | Planted mistakes caught, on bills it has never seen |
| Beat a plain script | More than 67 of 100 caught, with fewer than 28 false alarms |
| Work with the Wi-Fi off, and send nothing anywhere | It refuses any address but this computer |
| Survive a power cut | It carries on without asking the model anything twice |
| Never act without a person | Only approved findings reach the letter |
| Run on this laptop: i5-8365U, 16 GB, no graphics card | Target: under 5 minutes a bill |
| Cost nothing | No account, no key, no card |

It will **not** pay bills, contact suppliers, or decide who is honest.

## The one idea

**The model reads. The code decides.** A small model is good at messy text: strange layouts, short names, Roman Urdu. It is bad at sums, and a supplier can trick it. So it only copies what is on the bill and picks from a short list. Plain Python does every calculation, and a person approves the result.

```mermaid
flowchart LR
    F[Bill: text, PDF or photo] --> S1[Sandbox opens the file]
    S1 --> L[Loop: ask the model, run its tool, repeat]
    P[Agreed prices] --> R[Search by meaning]
    R --> L
    L -->|special terms| S2[Sandbox runs the model's sum]
    S2 --> L
    L --> J[(Journal on disk)]
    L --> C[Checks in plain Python]
    C --> H{Person approves?}
    H -->|yes| O[Letter to the supplier]
```

## Follow one bill through the system

The code's answers below come from a run of the finished program. The model's side was scripted, so yours may take a few more tries. The agreed prices are Rs 80 for soap, and Rs 350 for tea with "1 free with every 10".

```text
12 pcs Noo Sabun 100g @ 90 = 1,080
22 pcs Safa Black Tea 190 g @ 350 = 7,700
TOTAL  8,780
```

**1. The model copies the bill** by calling `save_lines` with two lines and the total. The code checks that every name and number is on the paper, that the lines add up, and searches the price list. It answers:

```text
Saved. Possible prices:
line 1, Noo Sabun 100g: P001 Noor Soap 100 g | P009 Noor Sugar 1 kg | P025 Safa Black Tea 190 g
line 2, Safa Black Tea 190 g: P025 Safa Black Tea 190 g | P040 Safa Milk 1 L | P009 Noor Sugar 1 kg
Next: choose_prices.
```

**2. The model chooses** `["P001", "P025"]`. The code notices that tea has terms: `line 2: quantity 22, terms: 1 free with every 10. Next: calculate for line 2.`

**3. The model writes one line of Python,** `print((quantity - quantity // 11) * price)`. It runs in the sandbox: `Line 2 should cost 7000. Next: finish.`

**4. The model calls `finish`.** From here on, no AI. Plain Python compares and finds:

| Line | Charged | Should be | Why |
| --- | --- | --- | --- |
| 1 | 1,080 | 960 | charged 90 each, agreed 80 |
| 2 | 7,700 | 7,000 | agreed terms not applied: 1 free with every 10 |

**5. A person looks, and presses y or n.** Four questions to the model, Rs 820 saved.

### What stops a mistake at each step

| Step | Who | What stops a mistake here |
| --- | --- | --- |
| 1 `save_lines` | Model copies the bill | Every name and number must really be on the bill, and the lines must add up |
| 2 `choose_prices` | Model picks from three offers per line | It cannot invent a price |
| 3 `calculate` | Model writes a sum for terms like "1 free with every 10" | Runs in the sandbox; can never be above the full price |
| 4 `finish` | Model says it is done | Refused while any line is unfinished |
| 5 checks | Code compares everything | No AI here |
| 6 review | Person answers y or n | The model has no tool that approves |

## Files

| File | Job | You write | Finished size |
| --- | --- | --- | --- |
| `config.py` | Settings, and refusing other computers | stage 1 | 24 lines |
| `model.py` | Talk to Ollama | stage 1 | 67 |
| `loop.py` | The heart of the harness | stage 2 | 40 |
| `prices.py` | Find the right price (RAG) | stage 3 | 74 |
| `tools.py` | What the model may do | stages 3, 4 | 137 |
| `sandbox.py` | The locked container | stage 4 | 44 |
| `checks.py` | Every calculation | stage 5 | 93 |
| `approval.py` | A person decides | stage 6 | 47 |
| `journal.py` | Survive a power cut | stage 7 | 50 |
| `trace.py` | See what happened | stage 8 | 20 |
| `inbox.py` | Open PDFs and photos | stage 10 | 58 |
| `mcp_server.py` | Let other AI apps ask | stage 11 | 26 |
| `server.py`, `desk/` | The page on this computer | stage 14 | 280, and the page |
| `case.py`, `cli.py` | One bill's facts; the commands | given | 67, 143 |

If your file is more than 1.5 times longer, stop and ask what you could delete.

## The folder, and why it looks like this

```text
offgrid/
  CLAUDE.md              rules Claude Code reads in every session. Short on purpose
  docs/
    ARCHITECTURE.md      this file: what we build and why
    BUILD_GUIDE.md       how to work with Claude, and the order of the stages
    stages/00 ... 13     one file per stage. Claude reads only today's
    PROGRESS.md          where we are. How a new session catches up
    SECURITY.md          the dangers, and what stops each one
    RESULTS.md           every measurement, also the bad ones
  .claude/
    settings.json        starts in plan mode; tests and private bills are locked
    skills/              the /stage and /finish commands
  src/offgrid/           the program
  tests/                 one file per stage: the promises the program makes
  evals/                 fake bills, and the measurements
  .github/workflows/     the pipeline
  data/                  fake bills, made by a command, never committed
  work/                  the journal and reports, never committed
  private/               real bills. Never leaves the laptop
```

- **Why `src/`:** tests then run against the installed package, as a user would have it. **Without it,** code can work on your laptop and fail for everyone else.
- **Why `tests/` and `evals/` are apart:** a test asks "is the code correct?" and has one right answer. An eval asks "how good is the AI?" and gives a score. Mixing them gives you tests that fail at random.
- **Why one flat folder and no layers:** 14 small files. Folders inside folders would hide more than they organise. **Change your mind** at around 40 files.

## Who may use whom

```text
cli ──> loop ──> tools ──> checks ──> case
                   └─────> sandbox
prices ──> case          inbox ──> sandbox
model, journal, approval, trace use nothing above them
```

Arrows go one way. `checks.py` does not know that a model exists, so no trick in a bill can reach it. The `work` loop does not know what a bill is, so you could use it for another job. **If you ever need an arrow backwards, stop.** Something is in the wrong file.

## The agreements between the parts

These names and shapes are fixed, because the tests depend on them.

| Thing | Shape |
| --- | --- |
| A tool's answer | `{"role": "tool", "tool_name": ..., "content": "words the model can act on"}` |
| A price | id, name, price, terms (empty, or words such as "5% off from 24 units") |
| A finding | bill, line (0 is the whole bill), kind, charged, expected, why |
| Table `steps` | run, n, messages, state, info. One row for every step, never changed |
| Table `findings` | id, body, state: `waiting`, then `approved` or `rejected`, once |
| Money | `Decimal`, never `float`: 0.1 + 0.2 is not 0.3 in floats |

## Decision notes

### 1. No agent framework

- **Chose:** my own loop of about 25 lines.
- **Rejected:** LangChain or LangGraph.
- **Why:** I want to understand and control every message. On a slow laptop each extra prompt word costs time, and frameworks add many.
- **What I give up:** ready-made connections and features.
- **What would change my mind:** many different agents, or a team that already uses one.

### 2. A container for the model's code

- **Chose:** a Docker container with no network, no files of ours, no special powers, and 45 seconds.
- **Rejected:** `exec` with a list of banned words (lighter), and gVisor or a virtual machine (stronger).
- **Why:** a list of banned words can always be escaped. A container limits what code can reach, whatever it says. It is free and runs on this laptop.
- **What I give up:** a hole in Docker itself would let code out, and Docker must be running.
- **What would change my mind:** strangers sending code directly, instead of through a model.

### 3. The 4B model, not the 9B

- **Chose:** `qwen3.5:4b`.
- **Rejected for now:** the 9B. **We have not measured it**, so this is a choice about speed and memory, not about quality.
- **Why:** the 4B already uses 3.4 GB and is slow here (see `RESULTS.md`). The 9B needs about twice the memory and time.
- **What I give up:** probably some accuracy. We do not know how much.
- **What would change my mind:** ten practice bills with the 9B that catch clearly more, on a laptop with a graphics card.

### 4. Show every match, also when nothing is wrong

- **Chose:** `offgrid check` prints each line with the agreed product, the fair total and the charged total.
- **Rejected:** showing problems only.
- **Why:** a wrong match or a skipped discount gives no finding. Without this list, nobody could ever notice it.
- **What I give up:** more to read, and a tired person may skip it. It shows mistakes, it does not stop them.
- **What would change my mind:** a shop owner who says they never read it.

### 5. Search by meaning alone

- **Chose:** rank prices only by how close their meaning is to the name on the bill.
- **Rejected:** adding a second ranking by spelling, which was the first design.
- **Why:** on 144 shortened practice names, meaning found the right price every time, spelling 126 times, and both together 139. The weaker ranking pulled right answers down.
- **What I give up:** a second opinion. The names are invented, so a real shop's spelling mistakes may be harder.
- **What would change my mind:** real bills where meaning misses a name that spelling finds.

### 6. A page on this computer, beside the commands

- **Chose:** `offgrid open` starts a small web server that only this computer can reach, and opens a page in the browser. It uses the same code as `check` and `review`.
- **Rejected:** a website (bills would leave the shop), a desktop program (a big package to build and update), and a framework such as React (a second language's tools for one page).
- **Why:** a shop owner will not type commands. The page shows the bill itself with the mistake circled, so the decision is easier to check.
- **What I give up:** a new door to defend. Any website open in the same browser can try to call it. It needs a secret key for each start, checks the address, and never shows bill text as code.
- **New package:** three.js 0.188.0 for the 3D bill, as two files inside the program, so it works without internet. The page also works without 3D.
- **What would change my mind:** a second user in the shop, who needs a login and a real server.

### 7. Put in a bill, and watch each step

- **Chose:** the page takes a photo, PDF or text file, shows every step with its scores, and opens with sample bills if no folder is given.
- **Rejected:** a public website that checks uploaded bills (they would leave the shop, and need a paid computer), and showing the model's private thinking.
- **Why:** people believe a result they can follow. Private thinking is off because it costs minutes for each step here. And it is a story the model tells, not a proof. What it **did**, and what the code answered, are facts from the journal.
- **What I give up:** a new way in for strange files. The size, the kind and the name are checked, and a file is still opened only in the sandbox.
- **What would change my mind:** a faster computer, where thinking costs seconds.

### 8. Visitors check their own bill, in their own browser

- **Chose:** the public page reads a photo or PDF on the visitor's device, with Tesseract.js and pdf.js, and checks the sums. This changes note 7, which said that the public page takes no bills.
- **Rejected:** uploading to a server. The reason in note 7 still stands: bills would leave their owner, and it costs money.
- **Why:** people try things before they install them.
- **What I give up:** 9 MB more in the project, and two packages to keep up to date. The page finds fewer kinds of mistakes than the program, and says so.
- **What would change my mind:** visitors who get many misread numbers.

### 9. A small digit network, trained here

- **Chose:** a small network of my own for handwritten digits, as a third witness beside the two readings of Tesseract. Trained on the 60,000 training digits of MNIST. It runs in the visitor's browser.
- **Rejected:** a big handwriting model (a far larger download), and letting the network decide alone.
- **Why:** Tesseract learned from fonts, and read 0 of 25 rows with digits by real people.
- **What stays the same:** the network only proposes. The sums and the grand total decide, and a person is asked when they do not agree.
- **What would change my mind:** if it accuses a shop wrongly, or hides a mistake, on unseen receipts. Then it goes.

## What can fail

| What fails | How you notice | What happens next |
| --- | --- | --- |
| Power cut in the middle of a bill | The bill has no result | Run the same command again. It carries on from the last step |
| Ollama is closed | "no answer from Ollama" | Start it and run again. Nothing is lost |
| Model misreads a number | "the number 13 is not on the bill" | The model gets the message and tries again |
| Model gives up | "NOT FINISHED, check it yourself" | No problems are reported for that bill. A person checks it by hand |
| Docker is closed | "Docker is not ready" | It stops, and nothing runs outside the sandbox. Start Docker and run again. It carries on from the last step |
| Photo is blurred | "Did you miss a line?", then NOT FINISHED or a wrong sum | The screen says it came from a photo. Compare it with the paper, or take a new photo |

## Left out on purpose

- **Bills that charge too little.** Offgrid does not mention them. [Should it? Write what you would tell the shop owner.]
- **Reading the list of received goods from paper.** A person types it.

## Cost at 1,000 bills a month

[An estimate, after stage 9: minutes per bill x 1,000. Is one laptop enough? What would you buy next, and what would it cost?]
