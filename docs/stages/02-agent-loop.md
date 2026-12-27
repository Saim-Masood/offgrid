# Stage 2. The loop that makes it an agent

| Branch | Time | Files | Tests |
| --- | --- | --- | --- |
| `02-agent-loop` | 2 h | `loop.py` | `tests/test_02_loop.py` |

**At the end you have:** About 25 lines that ask the model, run its tools, tell it the results, and know when to stop.

## The plan

Start Claude in plan mode and type `/stage 2`.

**A good plan has:**

- A drawing of the message list growing, step by step
- The step limit and the nudge, each tied to a test
- How it carries on when the last reply was never acted on. Stage 7 needs this

**Say no if:**

- It proposes a framework, a class or a planner agent
- It edits or summarises earlier messages

## Build

**Read:** *AI Engineering*, chapter 6, the part on agents.

**Idea:** an agent is a loop. Ask the model, do what it asks, tell it what happened, repeat. Like phoning a helper who can only talk: you are the hands.

**Write** `work` in `loop.py`. It is the heart of the project and about 25 lines.

- **Why a step limit:** a confused model can go round forever. **Without it,** one bad bill stops the whole night.
- **Why answer with a nudge when it only talks:** small models like to say "I will now save the lines" and stop. Your loop tells them what is next.
- **Why never change an earlier message:** Ollama keeps its work on the start of the conversation. If the start is identical, it skips it. **If you edit one early word,** your laptop reads everything again, every step.
- **The alternative:** one big prompt that does everything. Simpler, and you will measure it in stage 9.


## Done when

- [ ] All 8 tests pass
- [ ] You can write the loop on paper without looking

## Interview questions

1. Where is the AI in this loop, and where is ordinary code?
2. What stops it from running forever?
3. Why must earlier messages never change?
