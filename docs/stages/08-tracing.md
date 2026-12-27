# Stage 8. See every step

| Branch | Time | Files | Tests |
| --- | --- | --- | --- |
| `08-tracing` | 1 h | `trace.py` | `tests/test_08_trace.py` |

**At the end you have:** One command shows what happened on a bill and where the time went.

## The plan

Start Claude in plan mode and type `/stage 8`.

**A good plan has:**

- Using the journal that already exists, not a second log
- Which three numbers matter on your laptop

**Say no if:**

- It adds a logging library or a dashboard
- It sends traces to LangSmith

## Build

**Read:** *AI Engineering*, chapter 10, the part on monitoring.

**Idea:** when a bill goes wrong, you need to see where. The journal already knows. You only have to print it.

**Write** `timeline` in `trace.py`, then `uv run offgrid trace <run id>`.

**Look at "from cache".** On step 1 it should be low, and on later steps high. If it is not, something changed an early message. Find out what one step costs you in seconds.

- **Why not LangSmith here:** it is a cloud service, and these are private bills. **In Moving Target** the data is made up, so you will use OpenTelemetry and LangSmith there.
- **Why one record for recovery and tracing:** two records can disagree.

## Done when

- [ ] Both tests pass
- [ ] You know how many seconds one step costs, and how much comes from the cache

## Interview questions

1. What is the difference between a log and a trace?
2. How do you find out why one bill was slow?
3. Why not LangSmith here?
