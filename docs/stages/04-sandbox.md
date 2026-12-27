# Stage 4. A locked room for code nobody trusts

| Branch | Time | Files | Tests |
| --- | --- | --- | --- |
| `04-sandbox` | 3 h | `sandbox.py`, `tools.py` | `tests/test_04_sandbox.py` |

**At the end you have:** Code written by the model runs in a container with no internet, no files and no power, and is thrown away.

## The plan

Start Claude in plan mode and type `/stage 4`.

**A good plan has:**

- The attack first, without locks, so you see it work
- One lock at a time, with the attack it stops
- What happens to the container when time runs out

**Say no if:**

- It runs model-written code on your computer "just to test"
- It mounts a folder or `docker.sock` for convenience
- It builds the docker command as one string

## Build

**Read:** *AI Engineering*, chapter 5, the part on prompt attacks.

**Idea:** some prices have terms such as "1 free with every 10". The model writes a line of Python to work it out. **You must never run that code on your own computer.** It was written by something that has just read a stranger's text.

**First, feel the danger.** Build the container and run this in it, before you add any locks. It prints a web page, which means stolen data could go out the same way:

```powershell
uv run offgrid doctor --fix
docker run --rm offgrid-sandbox python -c "import urllib.request; print(urllib.request.urlopen('http://example.com').read()[:80])"
```

**Write** `command` and `run` in `sandbox.py`, and `calculate` in `tools.py`. Add these to `LOCKS` one at a time, and say what each stops:

| Lock | Stops |
| --- | --- |
| `--network=none` | Sending anything out |
| `--read-only` with `--tmpfs=/tmp:size=64m,noexec` | Changing the container's files |
| `--user=10001:10001` | Being the all-powerful root user |
| `--cap-drop=ALL` | Special powers Linux gives to programs |
| `--security-opt=no-new-privileges` | Getting those powers back |
| `--memory=512m`, `--cpus=1`, `--pids-limit=64` | Freezing your laptop |
| `--pull=never` | Quietly downloading a different image |

**Now attack it.** Six tests need real Docker, so check they say *passed* and not *skipped*. Then try to break out yourself for 15 minutes, and write what you tried in `LEARNING.md`.

- **Why "never above the full price":** a bill could trick the model into a huge "fair" total, and the overcharge would vanish.
- **Alternatives:** Python's `exec` with a list of banned words is always escapable. A virtual machine or gVisor is stronger. **Use those** when strangers send code directly.
- **What it does not stop:** a hole in Docker itself. Say that before an interviewer does.

Watch `bill-004`, which has two lines with special terms. Then write decision note 2 in `docs/ARCHITECTURE.md`.

## Done when

- [ ] All 20 tests pass, and **none are skipped**
- [ ] You spent 15 minutes trying to break out
- [ ] Decision note 2 is written

## Interview questions

1. Name four locks and the attack each one stops.
2. Why is a list of banned words in `exec` not a sandbox?
3. What could still get out?
