# Results

Write down every run, including the bad ones. A result you hide is one you cannot explain.

## My laptop

| Model | Tokens a second | Memory used |
| --- | --- | --- |
| `qwen3.5:4b` | 2.7, measured while other programs were running. To repeat on a quiet laptop | 3.4 GB in Ollama, 3.9 GB on the laptop |

## Finding the right price (stage 3)

Out of 144 shortened names, how often is the right price in the top three?

| Set | Spelling | Meaning | Both |
| --- | --- | --- | --- |
| practice | 126 | **144** | 139 (no longer used, see decision note 5) |

## Practice runs (stage 9)

| Date | Commit | What I changed | Caught | False alarms | Not finished |
| --- | --- | --- | --- | --- | --- |
| 27 Dec 2026 | before the first commit | Try 1: first version, `bill-001` only | 0 of 2 | 0 | 1 of 1: wrote `"null"` as a word |
| 27 Dec 2026 | before the first commit | Try 2: `"null"` accepted. Stopped after 2 attack bills | 0 of 2 | 0 | 1, and a second one stuck: wrote the terms as code |
| 27 Dec 2026 | 2455ac8 | Try 3: letter patterns for `calculate`, meaning search. **Only 2 of 10 bills so far, both with an attack.** Stopped because memory ran low | 2 of 2 | 0 | 0 of 2 |

The plain script on all ten practice bills: 10 of 10 ordinary mistakes with 6 false alarms, and 0 of 2 on the bills with an attack.

Time for the two finished bills: 322 and 340 seconds of model time, against a target of 300. The first one ran on a second Ollama that kept both models in memory, so it is a little faster than normal.

## One step alone: special terms

The real model, writing the sum for one line. "Right" means the right total.

| Wording of the tool | Cases | Right | Note |
| --- | --- | --- | --- |
| Examples with numbers | 8 | 8 | Two were luck: it copied the example |
| Clearer example, harder quantities | 6 | 3 | It copied again |
| Patterns with letters | 6 | 5 | One forgot `print` |
| The same, and a clearer error for a missing `print` | 2 | 2 | Only the kind that had failed |

## The code without the AI

A script that reads perfectly, on fresh sets (seeds 11 to 13), 27 Dec 2026.

| Reader | Bills | Caught | False alarms |
| --- | --- | --- | --- |
| Perfect, seed 11 | 48 | 58 of 58 | 0 |
| Perfect, seed 12 | 48 | 58 of 58 | 0 |
| One wrong product on every bill, seed 13 | 48 | 54 of 58 | 16 |

## The test run (once, after the last change)

Commit:

| Way | Caught of 100 | Likely range | False alarms | Attack bills caught of 20 | Minutes |
| --- | --- | --- | --- | --- | --- |
| script | | | | | |
| alone | | | | | |
| harness | | | | | |

## Ten mistakes, read by hand

Pick ten bills the harness got wrong. Run `offgrid trace` on each. Where did it go wrong: reading, matching, calculating, or stopping early?

| Bill | What went wrong | Where |
| --- | --- | --- |
| | | |
