# Stage 3. Search the prices and let the model act

| Branch | Time | Files | Tests |
| --- | --- | --- | --- |
| `03-tools` | 4 h | `prices.py`, `tools.py` | `tests/test_03_tools.py` |

**At the end you have:** The model can save lines, choose from three real prices, and finish, and it gets a useful sentence back when it is wrong.

## The plan

Start Claude in plan mode and type `/stage 3`.

**A good plan has:**

- Search first, measured with `evals.search`, before any tool
- One tool at a time, each with its tests
- The exact words the model sees for each mistake

**Say no if:**

- It suggests a vector database
- It sends the whole price list to the model
- It lets the model type a price instead of choosing one

## Build

**Read:** *AI Engineering*, chapter 6, the part on RAG.

**Part one, search.** "Noo Sabun 100g" on a bill is "Noor Soap 100 g" on the price list. Sending all 144 prices with every bill would be slow, so find the best three for each line. That is **RAG**: look things up first, then ask the model.

**Write** `pieces`, `by_spelling`, `by_meaning` and `search` in `prices.py`.

```powershell
ollama pull embeddinggemma
uv run python -m evals.search data/practice
```

On these bills, spelling alone finds the right price for 126 of 144 shortened names. **Predict which names it misses before you look.** Then write your three numbers in `docs/RESULTS.md`.

- **Why two ways:** spelling cannot know that *sabun* is soap. Meaning may confuse 100 g with 150 g. Each covers the other's weak side.
- **Why no vector database:** you have 144 prices. A list is instant. **Change your mind** at around 100,000.

**Part two, tools.** **Write** `use`, `save_lines`, `choose_prices` and `finish` in `tools.py`.

- **Why errors go back as words:** the model can read "line 2: choose from P1, P4" and fix it. **If you let it crash,** one small mistake ends the bill.
- **Why it may only choose offered ids:** a model that is unsure will invent "P999".
- **Why ask twice when the total is wrong:** either the model missed a line or the supplier cannot add. The first time you cannot know which.

**When the tests pass, watch your agent work for the first time:**

```powershell
uv run offgrid watch data/practice/bills/bill-001.txt --prices data/practice/prices.csv
```

It ends with `NotImplementedError: stage 5`, because nothing checks the prices yet. If the model gets confused, read what it saw, and improve a tool's description or an error message. That is most of an AI engineer's day.


## Done when

- [ ] All 13 tests pass
- [ ] Three search numbers in `docs/RESULTS.md`
- [ ] You watched `bill-001` from start to finish

## Interview questions

1. What is RAG, using this project as the example?
2. Why combine places and not scores?
3. A small model keeps failing at a tool. What do you change first?
