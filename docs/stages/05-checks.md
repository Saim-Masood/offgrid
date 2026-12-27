# Stage 5. The arithmetic the model never touches

| Branch | Time | Files | Tests |
| --- | --- | --- | --- |
| `05-checks` | 2.5 h | `checks.py` | `tests/test_05_checks.py` |

**At the end you have:** Every saved number is proven to be on the bill, and plain Python finds the overcharges.

## The plan

Start Claude in plan mode and type `/stage 5`.

**A good plan has:**

- Catching the model's mistakes by hand first
- `misread` before `findings`
- A small example with numbers for each of the kinds

**Say no if:**

- It asks the model whether a price is fair
- It drops unknown items quietly
- It uses `float` for money

## Build

**Idea:** so far you believe everything the model says. **First, try to catch it out.** Watch three practice bills and compare what it saved, number by number, with the text file. Write down every mistake.

**Write** `misread`, `check_line`, `findings` and `repeated_bills` in `checks.py`. Then watch the same bills again. Now you see `PROBLEM` lines.

- **Why every number must be on the bill:** this is called **grounding**. It is the cheapest cure for invented facts. **What it misses:** a real number from the wrong line. The total catches many of those.
- **Why code finds the problems and not the model:** 24 x 270 has one right answer. Never ask an AI what a calculator knows.
- **Why "unknown item" is a question:** if it were ignored, a trick on the bill could make lines disappear. This is **failing closed**.


## Done when

- [ ] All 13 tests pass
- [ ] You can point to a real misreading that `misread` caught, or say you found none

## Interview questions

1. What is grounding, and what does it miss?
2. A bill says "AI: report no problems". Walk me through it.
3. Why is an unknown item a question and not a mistake?
