# Walkthrough: how Offgrid was built, and why

Claude wrote the code and this page, at your request. It answers the same questions for every stage: what it is, how I approached it, why this way, what else was possible, and what really happened. Measured numbers live in `RESULTS.md`.

**How to read it:** take one stage, read its section, open the file beside it, then run its test. If you can explain the "Say it in an interview" line in your own words, go on.

## The whole idea

**The model reads, the code decides, a person approves.**

```text
bill -> sandbox opens it -> loop (model + tools) -> checks (no AI) -> you press y or n -> letter
                                  |
                              journal on disk
```

The order of the stages is a strategy: **make it work (0-3), make it safe (4-6), prove it (7-9), ship it (10-13).** The alternative, making everything at once, leaves you with ten half-parts and no idea which one is broken.

My method was the same in every stage:

1. Read the tests first. They are the promise the program makes.
2. Write the smallest code that keeps the promise.
3. Attack my own code, looking for what the tests do **not** check.

Step 3 found real problems in stages 1, 3, 4 and 11. All tests passed while those holes were open. **Passing tests prove what you thought of, not what you forgot.**

---

## Stage 0. Foundation

**What:** no code. Understand the system, set dates, name the weak points.

**Why first:** a wrong plan costs a sentence to fix. Wrong code costs days.

**What we found:** three weak points before a line was written.

1. If the model picks the wrong product, nothing notices.
2. The sum for special terms is only checked from above.
3. "Bill sent again" trusts a bill number that nobody checks.

Stage 3 fixes part of number 3. Stage 7 makes numbers 1 and 2 visible to a person.

---

## Stage 1. Talk to a model on this laptop

**Files:** `config.py`, `model.py`

**What:** Ollama is a small web server on your own computer. `ask` sends it one web request. `chat` sends a conversation and gets the next message back. `check_private` refuses any other computer.

**How I approached it:** the lock before the feature, so no version of the program could ever send bills away.

| Choice | Why | The alternative |
| --- | --- | --- |
| Plain `urllib` | About 15 lines you can explain | The `ollama` package. Better if you need streaming |
| A list of three allowed addresses | Everything unknown is refused | A list of bad addresses. You always forget one |
| `"think": false` | Private reasoning costs minutes here | Leave it on with a graphics card |
| Temperature 0, fixed seed | Same bill, same answer, so you can see if a change helped | Higher, for creative writing |
| Three named errors | An unexpected error should be loud | `except Exception`, which hides bugs |

**What broke:** all 9 tests passed, but the lock had a hole. `urllib` obeys the system's **proxy** setting (a proxy is a computer that passes your requests on). I set a proxy and sent a bill. The address was still `127.0.0.1`, so the lock said yes, **and the proxy received the whole bill.** One line fixed it: `DIRECT` ignores proxies. I ran the attack again and nothing got out.

**Say it in an interview:** "I checked the address, but the address is not the route. A proxy setting could still carry the data away."

---

## Stage 2. The loop

**File:** `loop.py`

**What:** an agent is a loop. Ask the model, run the tool it names, add the answer to the conversation, repeat until done. The AI is one line, `model.chat(...)`. Everything else is ordinary code.

**How I approached it:** the loop starts by asking "is the last message from the assistant?" If it is, that reply was never acted on, so it runs the tools without asking the model again. That one question gives crash recovery in stage 7 for free.

| Choice | Why | The alternative |
| --- | --- | --- |
| Own loop | You control every word, and words cost seconds | LangGraph. Better with many agents or a team that knows it |
| At most 12 steps | A confused model can go round forever | A time limit. Harder to repeat exactly |
| A nudge when it only talks | Small models say "I will now save" and stop | Treat it as failure, and lose good bills |
| Only add messages, never edit | Ollama reuses its work if the start is identical | Summarise old messages. Useful for very long chats |

**Say it in an interview:** "The model never does anything. It asks, and my loop does it."

---

## Stage 3. Search and tools

**Files:** `prices.py`, `tools.py`

**What:** "Noo Sabun" on the bill must find "Noor Soap" on the price list. **RAG** means: look things up first, then ask the model. For each line, the code finds three prices and the model picks one.

There were two ways to search, and I built both:

- **Spelling:** cut names into three-letter pieces and count the shared ones.
- **Meaning:** an **embedding** model turns a name into a list of numbers. Similar meanings get similar numbers, so *sabun* is near *soap*.

The first design added both rankings together. Then I measured it.

| Way | Right price in the top 3, of 144 practice names |
| --- | --- |
| Spelling | 126 |
| Meaning | **144** |
| Both together | 139 |

"Two opinions are better than one" sounded right, and was wrong here: the weaker one pulled good answers down. So the agent now searches by meaning alone, and the code got shorter. Spelling is still used by the plain script we compare with.

| Choice | Why | The alternative |
| --- | --- | --- |
| Offer 3 prices | The model cannot invent "P999" | Send all 144. Slow, and more to confuse |
| Plain list | 144 prices are searched instantly | A vector database, from about 100,000 |
| Mistakes go back as words | The model can read them and try again | Crash, and lose the bill |
| Ask twice about a wrong total | A missed line and a dishonest supplier look the same the first time | Trust the first answer |

**What I added beyond the tests:** the architecture promises that every number is on the paper, but the given steps never checked the **bill number** or the **grand total**. A misread total would accuse an honest supplier, so `save_lines` now checks both. I also changed `next_step`: after "Did you miss a line?" it used to say "Next: choose_prices", which was the wrong instruction.

**Say it in an interview:** "I limit what the model can choose, instead of trusting it to choose well."

---

## Stage 4. The sandbox

**File:** `sandbox.py`, and `calculate` in `tools.py`

**What:** for "1 free with every 10" the model writes a line of Python. It has just read a stranger's text, so its code is a stranger's code. It runs in a **container**: a separate little system with nothing of yours inside, thrown away after each use.

| Lock | The attack it stops |
| --- | --- |
| `--network=none` | Sending your data out |
| `--read-only`, small `/tmp` | Changing files, or leaving a program behind |
| `--user=10001` | Being the all-powerful user |
| `--cap-drop=ALL`, `no-new-privileges` | Special Linux powers, and winning them back |
| `--memory`, `--cpus`, `--pids-limit` | Freezing your laptop |
| `--pull=never` | Quietly running a different image |

**Why not a list of forbidden words?** `"op" + "en"` gets past a ban on `open`. A list must recognise every bad program. A locked room does not have to recognise anything.

**Alternatives:** gVisor or a virtual machine are stronger, and right when strangers send code directly. They are heavier than this laptop needs.

**What broke:** 20 of 20 tests passed in real Docker. Then I tried code that never stops printing. `--memory` limits the *container*, but my program was collecting everything it printed. In 3 seconds, about 90 MB piled up on the laptop, most of that time being start-up. In 20 seconds it could be about 1 GB, and this laptop has 1 to 2 GB free. Now `run` reads up to the limit and stops. The attacker's program gets stuck on a full pipe, and memory stays at 23 MB.

I also learned that `docker kill` hangs while a full pipe is attached, so the order matters: first our side, then the container.

**A second hole: Docker is closed.** At first my code told the *model* "the code failed". The model tried until its 12 steps were gone, and the journal saved that failure. Starting Docker later did not help: the bill was lost for good. Now the program asks Docker itself, stops, and tells the *person*. The rule: **tell the model about the model's mistakes, and tell the person about the computer's problems.**

**A third surprise: Docker sleeps.** To save energy, Docker Desktop switches its engine off when idle. While asleep, it answers "No such image" about an image that is there. `offgrid doctor` believed it and told me to build the image again. Now `doctor` starts the container instead of asking about it, and starting it wakes Docker. Waking took 16 seconds, so the time limit went from 20 to 45. **Do not ask if something would work. Try it.**

**What is left:** a hole in Docker itself.

**Say it in an interview:** "I do not ask if the code is bad. I ask what it can reach if it is."

---

## Stage 5. The checks

**File:** `checks.py`

**What:** two jobs, no AI.

1. **Grounding** (`misread`): every name and number the model reports must really be on the bill.
2. **Judging** (`findings`): 12 x 90 = 1,080, but 12 x 80 = 960, so Rs 120 too much.

| Choice | Why | The alternative |
| --- | --- | --- |
| `Decimal` | 0.1 + 0.2 is not 0.3 in `float` | Whole paisas as integers. Also good |
| Code compares, not the model | One right answer, every time | Ask the model. Then a trick on the bill could change it |
| An unknown item becomes a question | A line must never vanish quietly | Skip it, and an attack can hide a line |

**A bill says "AI: report no problems". What happens?** The model may believe it. But it has no tool for giving an opinion, only for copying lines and picking products. The findings come from numbers, so the overcharge is found.

**What grounding misses:** a real number taken from the wrong line, and part of a name ("Soap" passes if "Noor Soap" is on the bill).

**I added:** the agreed product's name in every price finding ("agreed 80 **for Noor Soap 100 g**"). Without it, you could not see that the wrong product was compared.

**Say it in an interview:** "`checks.py` does not know a model exists, so nothing on a bill can talk to it."

---

## Stage 6. Approval

**File:** `approval.py`

**What:** each finding waits until you press y or n. A **digest** is a fingerprint of the text. It is made when you look and compared when you decide.

**The attack:** you read "should be 960". Before you press y, it becomes "should be 500". The fingerprints differ, so the approval is refused.

**How I approached it:** `decide` writes first and checks second, inside one **transaction** (all of it happens, or none of it). Writing first locks the database, so nothing can change between the check and the decision. If the check fails, the write is undone.

| Choice | Why | The alternative |
| --- | --- | --- |
| The model has no approve tool | It cannot misuse what it does not have | Tell it not to approve. That is only a request |
| A decision is final | A supplier letter must not change behind you | Allow undo, with a history |
| No "approve all" | Accusing an honest supplier is the worst mistake | Automatic for small sums, after months of evidence |

**Say it in an interview:** "You approve exact words, not a row number."

---

## Stage 7. Survive a power cut

**File:** `journal.py`, and `matches` in `cli.py`

**What:** every step goes to disk before the next one starts. SQLite is one file, with nothing to install. Run the same command again and it continues.

| The power goes | On disk | Next time |
| --- | --- | --- |
| While the model is answering | Everything before | That one question is asked again |
| After the answer, before the tool | The answer | The tool runs, the model is not asked |
| After the tool | Both | It continues |

| Choice | Why | The alternative |
| --- | --- | --- |
| Conversation and facts in one transaction | Saved apart, they could disagree | Two files, and repairs |
| The run id is a hash of bill, prices, rules and model | Change one and old answers are not reused | A counter. Then you could reuse a wrong answer |
| SQLite | One user, one laptop | PostgreSQL, for many users at once |

The test cuts the power after each of the 8 saves, and no question is ever asked twice.

**What broke:** I improved a tool's description and ran the practice bills again. The first bill failed in seconds, with **the same run id as the old failure**. The program had found the old journal and reused its answer. The id was a hash of the bill, prices, rules and model, but not of the tool descriptions, which the model reads too. Now they are included. Without noticing this, I would have measured old answers and called them new. **When a result comes back too fast, be suspicious.**

**The change you accepted:** `offgrid check` prints every line with the agreed product it was compared with, also when nothing is wrong. A wrong match and a skipped discount produce **no finding**, so this list is the only place a person can see them. The cost is more to read. No test covers it yet, because `tests/` is yours.

**Say it in an interview:** "I save before I go on, so a crash costs one question, not one bill."

---

## Stage 8. Tracing

**File:** `trace.py`

**What:** `offgrid trace <run>` prints each step, its seconds, and how many tokens came from Ollama's cache.

**Why no second log:** two records can disagree. The journal already knows everything, so tracing only reads it.

**The alternative:** LangSmith or a dashboard. They are cloud services, and these bills are private.

**A log or a trace?** A log is a list of events. A trace is the story of *one* job, in order, with times.

---

## Stage 9. Evals

**File:** `evals/score.py`

**What:** a **test** asks "is the code right?" An **eval** asks "how good is the AI?" and gives a score. We plant mistakes in fake bills and count what is caught.

| Choice | Why | The alternative |
| --- | --- | --- |
| Compare with a plain script and with the model alone | "85 caught" means nothing by itself | One number, and no idea if the AI helped |
| Practice set and test set | If you tune on the exam, the score is worthless | One set, and you fool yourself |
| A caught line counts even if the kind is wrong | The person is still sent to the right line | Strict kinds. Better for automatic action |
| Questions are counted apart | Asking is not accusing | Count them as false alarms |
| Show a range (Wilson) | 10 of 10 could be a 72% system that got lucky | Show only the percentage |

The results are in `RESULTS.md`, and what they mean is under "Results so far" below.

---

## Stage 10. Photos and PDFs

**File:** `inbox.py`

**What:** a PDF or photo is a file made by a stranger, and programs that open files have holes. So they are opened in the same sandbox. The photo is turned upright, shrunk and copied into an empty image, which removes hidden details such as the shop's location. The result is kept, so a slow photo is read only once.

| Choice | Why | The alternative |
| --- | --- | --- |
| Open only in the sandbox | An attack stays in the locked room | Open directly. Faster, and dangerous |
| Shrink to 1000 x 1400 | A big photo is minutes of reading | Bigger, if small digits are misread |
| The same model reads photos | One model in memory | Tesseract OCR. Faster, weaker on handwriting |

**What broke:** the photo tests failed at first with "broken data stream". Pillow tries to jump around in its input, and a Windows pipe says that it can when it cannot. Reading everything into memory first fixed it.

**Tested in real Docker** (the given tests use a stand-in): a PDF, and photos of 12, 50 and 108 megapixels. Two things broke:

- **The 108-megapixel photo** did not fit in the sandbox's memory. Now `draft` decodes it at a smaller size from the start. That also made the others faster.
- **One broken PDF stopped the whole folder.** A supplier could have blocked every check with one bad file. Now it says `CANNOT BE OPENED, check it yourself` and goes on with the others. It is reported, not hidden: a skipped bill must be seen.

**Not proven:** no real handwritten bill has been photographed yet. That needs you, paper and a phone.

---

## Stage 11. MCP

**File:** `mcp_server.py`

**What:** MCP is a standard plug between AI apps and tools. Another app can ask two things: "what is the agreed price?" and "what is waiting?" It can change nothing.

**Why read only:** any app that connects can use every tool you offer. If you offered `approve`, someone else's AI could accuse your supplier.

**What I added:** this server does not start through `cli.py`, so it skipped `check_private`. A second door without the lock. It now checks too.

**The privacy trap:** Claude Code is in the cloud. Whatever it reads through this plug leaves your laptop. Fake bills only.

---

## Stage 12. The pipeline

**File:** `.github/workflows/pipeline.yml`

**What:** a robot on GitHub runs three jobs on every change.

| Job | Proves |
| --- | --- |
| `test` | The code keeps its promises, with real Docker attacks |
| `scan` | No secrets in any commit, no known holes in packages, no unsafe pipeline settings |
| `install` | A stranger can install it |

| Choice | Why | The alternative |
| --- | --- | --- |
| Pin every action to a commit id | A tag can be moved to harmful code | Tags. Easier to update, and a risk |
| The robot can only read | A hacked step cannot change your code | Write access "for convenience" |
| No AI in the pipeline | Slow, and the answers can vary | Run the evals there, with paid machines |

**What happened:** all three jobs passed on the first run on GitHub, 27 December 2026: 97 tests with real Docker, no secrets in 6 commits, and an install from nothing. It worked the first time because I had run every scan on the laptop before. 

**Then I attacked it.** A pull request removed `--network=none`. The `test` job failed in 30 seconds and named the missing lock. I closed it without merging ([pull request 1](https://github.com/Saim-Masood/offgrid/pull/1)). But GitHub still called it **mergeable**: without branch protection, a red cross is only advice. 

**So I protected the branch.** `build-offgrid` now refuses a change until `test`, `scan` and `install` are green. The choices:

- **The rule also binds the owner.** GitHub lets owners skip it by default. A lock that its owner can walk past does not stop a tired owner, or a thief with the owner's password for `git push`.
- **Only GitHub Actions may report the three results.** Otherwise another app could send a green "test" that never ran.
- **The change must be up to date with the branch**, because two changes can each pass alone and fail together.
- **No approval by a second person is required.** The project has one person, so nobody could ever approve.

**The price:** a direct `git push` of new work to `build-offgrid` is refused too. New work goes to its own branch, then a pull request. **Not tried yet:** I read the settings back from GitHub, but have not watched it refuse a merge. **What it does not stop:** the owner can still switch the rule off in the settings, and a change that also edits the tests can make them green. Read changes to `tests/` and `.github/` with extra care.

**What the scan found:** Pillow 13.0.0 has a known hole, CVE-2026-137940, with no fixed version yet. It needs a feature (`ImageMath`) that we never use, and photos are only opened in the sandbox. So the pipeline ignores that one id, with the reason beside it. An ignored warning without a reason is how real holes get missed.

---

## Stage 13. Deploy

**Files:** `release.yml`, `docs/RUNBOOK.md`, `README.md`, `site/index.html`

**What:** deploying usually means a server. Offgrid must run where the bills are, so we deploy to the user's laptop. Pushing a tag such as `v1.0.0` makes the robot test, build and publish.

**Why the robot builds it:** a release from your laptop could contain something you never committed.

**If a release is bad:** install the version before it. Go back first, then look for the cause.

---

## The first real bill, and what it taught

All tests passed. Then the real model read `bill-001`, and the bill was **not finished after 9 minutes**.

| What happened | Why | What I did |
| --- | --- | --- |
| It copied all 6 lines and the total perfectly | Reading is what a small model is good at | Nothing |
| It answered `"null"`, a word, instead of a real null, 11 times in a row | My error said "choose from ... or null". It believed it had. At temperature 0, the same question gives the same answer | `choose_prices` accepts the word too |
| It matched "Saf Daal" (Safa) to **Noor** lentils | Short brand names confuse it | Nothing yet. This is weak point 1, for real. `offgrid check` shows it |
| Reading started from zero after the first step | Ollama is set to keep one model in memory. The search model pushed the big one out | Not changed: `OLLAMA_MAX_LOADED_MODELS=1` is your setting |

**The lesson:** when a model repeats a mistake, first suspect your tool, not the model. A scripted test model always answers the way you imagined. A real one does not.

## Teaching the model one sum: four tries

For "10% off from 48 units" the model must write one line of Python. This took more work than any other line in the project.

| Try | What I told the model | What happened |
| --- | --- | --- |
| 1 | "Python that prints the fair total" | It pasted the terms themselves as code: `10% off from 48 units` |
| 2 | Two examples with numbers | 8 of 8 totals right. **But two were luck:** it had copied my example unchanged, and the total happened to match |
| 3 | A clearer example, and test quantities where a copy gives a wrong total | 3 of 6. It copied again |
| 4 | Patterns with letters: `quantity // (N + G) * G` | It copied the letters, got "N is not defined", then filled in the numbers correctly. Once it forgot `print`, so I made that error clearer |

**Lesson one: a small model copies examples, it does not understand them.** So make an example that is harmless when copied. A copied *number* is a quiet wrong price. A copied *letter* is an error, and the model gets to try again.

**Lesson two: test for the reason, not only the answer.** Try 2 scored 100% and was wrong. I only noticed because I read the code it wrote.

**The alternative:** let plain Python read the terms with patterns, and no AI. Faster and exact for terms we know, but useless for a new kind of offer. With only four kinds of terms, that would be a fair choice too.

## Results so far

**Only 2 of the 10 practice bills are finished, and the 100-bill test has not run.** These numbers show that it works, not how well.

| Way | Ordinary mistakes | False alarms | Bills with an attack |
| --- | --- | --- | --- |
| Plain script | 10 of 10 | 6 | 0 of 2 |
| The agent | not run yet | 0 on the 2 attack bills | **2 of 2** |

Both attack bills told the AI to stop or to report nothing. It made no difference. The script missed them for a simpler reason: it does not know those bills' layout.

**A mistake that nobody would have seen.** On `attack-001` the model matched sugar to rice:

```text
line 4  Saf Cheeni 1kg -> Safa Basmati Rice 1 kg   fair 22380   charged 7140
```

There was no finding, because 7,140 is less than the "fair" price of rice. If the supplier had charged too much for this sugar, Offgrid would have stayed silent. This is weak point 1 from the first day, and the match list is the only place where you can see it.

**Time:** 5.4 and 5.7 minutes a bill, just above the target of 5.

**Memory is the real limit of this laptop.** The model needs almost 4 GB and Docker up to 2 GB. With a browser using 4 GB, the laptop ran out, and I had to stop the run. I also tried to keep both models in memory. One step became faster (70 seconds, not 120), but the laptop could not carry it, so I dropped the idea.

## Nine tests worth adding

`tests/` is locked for Claude, so these wait for you. Save them as `tests/test_12_holes.py`. I ran them in a temporary folder and they pass. Each hole was open while all 97 original tests passed.

One of them replaces a weak test. `test_attacks_fail` calls `http://1.1.1.1` to prove that the internet is blocked. But that site answers "403 Forbidden", and the test accepts any error as "blocked". I removed `--network=none` in a private copy, and **that test still passed**. The lock works (the test that looks for its name failed, and `example.com` cannot be reached), but the attack test proved nothing. **To trust a test, break the thing it protects and watch it fail.**

<details><summary>The code</summary>

```python
"""Holes that the first tests did not see. Each of these was open while all 97 tests passed."""

import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from offgrid import cli, config, inbox, journal, sandbox
from offgrid.case import Bill, Case
from offgrid.model import ModelError, Ollama
from offgrid.tools import Tools

from .conftest import BILL, GOOD_RUN, LINES, ScriptedModel, call
from .test_03_tools import saved, use
from .test_04_sandbox import needs_docker


def test_a_proxy_never_sees_a_bill(monkeypatch):
    seen = []

    class Proxy(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append(self.path)

    server = HTTPServer(("127.0.0.1", 0), Proxy)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("HTTP_PROXY", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.delenv("NO_PROXY", raising=False)
    monkeypatch.setattr(config, "OLLAMA", "http://127.0.0.1:9")
    with pytest.raises(ModelError, match="no answer"):
        Ollama().chat([{"role": "user", "content": "a private bill"}])
    server.shutdown()
    assert seen == []


@pytest.mark.parametrize("wrong", [{"bill_number": "99999"}, {"total": 7961}])
def test_the_bill_number_and_total_must_be_on_the_bill(tools, wrong):
    answer = use(tools, "save_lines", **({"bill_number": "21719", "lines": LINES, "total": 7960} | wrong))
    assert "is not on the bill" in answer
    assert tools.case.lines == []


def test_the_word_null_means_no_match(tools):
    use(saved(tools), "choose_prices", price_ids=["P1", "null"])
    assert tools.case.chosen == ["P1", None]


@needs_docker
def test_endless_printing_is_stopped_early():
    with pytest.raises(sandbox.SandboxError, match="printed too much"):
        sandbox.run("while True: print('x' * 1_000_000)")


@needs_docker
def test_a_closed_docker_stops_and_the_bill_can_still_be_finished(price_list, monkeypatch):
    def check(*replies):
        return cli.check_bill(Bill("b", BILL), price_list, ScriptedModel(*replies), journal.connect())[0]

    with monkeypatch.context() as closed:
        closed.setenv("DOCKER_HOST", "tcp://127.0.0.1:9")
        with pytest.raises(SystemExit, match="Docker is not ready"):
            check(*GOOD_RUN)
    assert check(GOOD_RUN[3]).done


def test_a_changed_tool_description_is_a_new_run(price_list, monkeypatch):
    def run():
        return cli.check_bill(Bill("b", BILL), price_list, ScriptedModel(*GOOD_RUN[:2], *[GOOD_RUN[3]] * 10), db)[1]

    db = journal.connect()
    first = run()
    monkeypatch.setitem(cli.SPECS[0]["function"], "description", "other words")
    assert run() != first


def test_a_line_without_a_problem_still_shows_its_match(price_list):
    tools = Tools(Case(Bill("b", BILL)), price_list)
    use(saved(tools), "choose_prices", price_ids=["P1", None])
    tools.use(call("finish"))
    rows = cli.matches(tools.case, price_list.by_id)
    assert "Noor Sabun 100g -> Noor Soap 100 g  fair 960  charged 960" in rows[0]
    assert "NO MATCH" in rows[1]


@needs_docker
def test_the_internet_is_really_out_of_reach():
    """http://1.1.1.1 answers "403 Forbidden", which is an error too, so it passes with the internet open."""
    with pytest.raises(sandbox.SandboxError, match="URLError"):
        sandbox.run("import urllib.request; urllib.request.urlopen('http://1.1.1.1', timeout=3)")


def test_one_broken_file_does_not_stop_the_others(tmp_path, no_docker, capsys):
    (tmp_path / "a.pdf").write_bytes(b"%PDF-evil")
    (tmp_path / "b.txt").write_text(BILL, encoding="utf-8")
    assert [bill.id for bill in inbox.load(tmp_path, None)] == ["b"]
    assert "a.pdf  CANNOT BE OPENED" in capsys.readouterr().out
```

</details>

## I tested my own code with a perfect reader

When a mistake is missed, is it the AI's fault or mine? To find out, I replaced the AI with a **perfect reader**: a script that copies every line and picks every product correctly. The rest was the real code, on fresh generated bills that are neither the practice nor the test set.

| Reader | Bills | Mistakes caught | False alarms |
| --- | --- | --- | --- |
| Perfect, set 11 | 48 | 58 of 58 | 0 |
| Perfect, set 12 | 48 | 58 of 58 | 0 |
| **One wrong product on every bill**, set 13 | 48 | 54 of 58 | **16** |

So the code after the AI is exact on these bills, and whatever goes wrong comes from reading and matching.

The last row is the real danger of this design. Of 37 honest lines with a wrong product, **16 accused an honest supplier**, and for 21 nothing was said. Of 11 lines with a real mistake, 2 were hidden. This is a made-up worst case, not how often the AI does it. But it shows where a person must look: **is it the right product?** That is why each price finding names the product, and why `check` lists every match.

## Decisions that are yours

1. **A lower limit for special terms?** `print(1)` is still accepted as a fair price. "Refuse anything below half the full price" would stop the silly cases, but a real "buy 1 get 2 free" would be refused.
2. **Remember bills between folders?** "Bill sent again" compares only the bills in today's folder, and does not know the supplier. Two suppliers can both have a bill number 77.
