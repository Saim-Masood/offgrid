# Stage 1. Talk to a model on your own laptop

| Branch | Time | Files | Tests |
| --- | --- | --- | --- |
| `01-local-model` | 2 h | `config.py`, `model.py` | `tests/test_01_model.py` |

**At the end you have:** A Python function that sends a conversation to Ollama and gets the next message back, plus a lock that refuses any other computer.

## The plan

Start Claude in plan mode and type `/stage 1`.

**A good plan has:**

- `check_private` first, because the privacy promise comes before the feature
- `ask`, tested alone, before `chat`
- The three errors you will handle, by name: model missing, Ollama closed, too slow

**Say no if:**

- It adds the `ollama` package, or a class for settings
- It catches `Exception`
- It wants to download the 9B model

## Build

**Read:** nothing yet. Build first.

**Idea:** Ollama is a small web server on your own laptop. You send it a conversation, it sends back the next message. That is all "using an AI" ever means.

**Write** `check_private` in `config.py`, then `ask` and `Ollama.chat` in `model.py`.

```powershell
uv run pytest tests/test_01_model.py
ollama pull qwen3.5:4b
uv run offgrid speed
```

Write the speed in `docs/RESULTS.md`. I expect roughly 4 to 8 tokens a second on your laptop. That is an estimate; yours is the real number. A token is about three quarters of a word.

**Now switch off the Wi-Fi and run `speed` again.** It still works. That is the project in one sentence.

- **Why `"think": false`:** this model can write hundreds of words of private reasoning before a one-word answer. At your speed that is minutes. **Without it,** 100 bills would take days.
- **Why temperature 0 and a fixed seed:** the same bill should give the same answer, or you cannot tell whether a change helped.
- **Why no Ollama package:** one web request is about 15 lines you can explain. **The alternative,** the `ollama` package, is better if you need streaming.
- **Why the 4B model:** the 9B is smarter and fits in 16 GB, but would be about half as fast. You can compare them in stage 9.


## Done when

- [ ] All 9 tests pass
- [ ] `uv run offgrid speed` works with the Wi-Fi off
- [ ] Your real speed is in `docs/RESULTS.md`

## Interview questions

1. What travels between your program and Ollama, exactly?
2. Why refuse a model whose name ends in `cloud`?
3. What does temperature 0 not guarantee?
