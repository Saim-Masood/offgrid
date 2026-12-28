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

## Handwritten receipts on the public page (28 December 2026)

Receipts drawn with six handwriting fonts, on ruled or plain paper, with shadows, slightly turned. **Not real handwriting, so real results will be worse.** "Old" is the page from the same day, before this change.

| Set | Lines read right, old | New | Receipts with a false accusation, old | New | Wrong line not questioned |
| --- | --- | --- | --- | --- | --- |
| 18 used while building | 41 of 69 | 55 of 69 | 7 | 0 | 0 |
| 18 unseen, first try | 41 of 72 | 55 of 72 | 9 | 0 | **1**, then I changed a rule |
| 18 new unseen, after that change | 41 of 79 | **62 of 79** | 8 | **0** | **0** |

Of the 7 planted mistakes in the last set, 5 were pointed out. The other 2 stood in receipts where a row was not recognised. The page asked about those receipts too, but at another place. In all three sets, 35 receipts had something wrong or misread, and the page was silent about none.

The price: it asks. In the last set it asked about 26 of 76 lines.

After this measurement I fixed one bug (a heading with the word TOTAL). The numbers above were counted again from the same readings and did not change.

## Eight kinds of difficult photo on the public page (28 December 2026)

48 generated photos that were not used while building the rules, six of each kind. Measured in the real page, in a browser.

| Kind | Rows | Read right by itself | False accusations | Something wrong, and silent |
| --- | --- | --- | --- | --- |
| Faded print | 26 | 25 | 0 | 0 |
| Neat handwriting (font) | 25 | 22 | 0 | 0 |
| Dark, blurred photo | 24 | 22 | 0 | 0 |
| Photo on its side | 23 | 22 | 0 | 0 |
| Messy handwriting (font, bent) | 20 | 6 | 0 | 0 |
| "Doctor" handwriting (joined font, bent, crossed out) | 24 | 6 | 0 | 0 |
| **Digits written by real people** (MNIST) | 25 | **0** | 0 | 0 |
| No receipt at all | 0 | - | 0 | - |

- **Read this honestly:** the page cannot read the numbers of real, untidy handwriting. It shows close-ups, a person types the numbers, and the page does the sums.
- One picture of the six without a receipt was taken for one: the page asked about 3 places.
- The slowest photo took 22 seconds, with three browsers working at once. A photo on its side takes longest.
- After the measurement I limited the guessing (a hang), cleaned names, and stopped address and date rows from being items. The table was counted again from the same readings: rows read right, false accusations and silent mistakes did not change.
- The photos are made by a program. **No real receipt from a shop is measured yet.**

## With the trained digit network (28 December 2026)

**The network alone:** 99.03% of the 10,000 MNIST test digits, which were not used for training. The copy in JavaScript gives the same number.

**The whole page:** 48 new photos, not used while building. Rules frozen before, measured once. Both columns are the same photos.

| Kind | Rows | Right without the network | Right with it |
| --- | --- | --- | --- |
| **Digits written by real people** | 24 | 2 | **18** |
| Messy handwriting (font) | 24 | 9 | **16** |
| "Doctor" handwriting (font) | 22 | 3 | 8 |
| Neat handwriting (font) | 25 | 23 | 25 |
| Dark, blurred photo | 27 | 24 | 25 |
| Photo on its side | 20 | 20 | 20 |
| Faded print | 22 | 19 | **18** |
| **Together** | **164** | **100** | **130** |

False accusations: 0 of 48 photos. Something wrong and the page silent: 0 of 48.

- **99% for one digit is not 99% for a receipt.** One row has about 7 digits, and they must first be found and cut apart.
- **The digits are real, the receipts are not.** They stand side by side, seldom touch, and the names are a font. Expect worse on real paper.
- Joined "doctor" writing is still mostly not read: 8 of 22.
- If Tesseract misses a whole row, the network never sees it. The total then does not fit, and the page asks, but maybe at another row.
- Six photos of a kind are few. One row more or less, as in faded print, can be chance.
- Of the six pictures without a receipt, some still get questions (4 in all).

**Do it again:**

```text
uv run --with torch --with numpy --with pillow python -m evals.train_digits <MNIST folder>
uv run python -m evals.draw_receipts <MNIST folder> <new folder> 500 6
node evals/page.mjs <new folder>
```

MNIST is four files, for example from `github.com/fgnt/mnist`. They are not in this project. The scripts use Windows fonts and Microsoft Edge.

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
