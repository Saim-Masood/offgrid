# Stage 12. A robot that checks every change

| Branch | Time | Files | Tests |
| --- | --- | --- | --- |
| `12-pipeline` | 3 h | `.github/workflows/pipeline.yml` | the pipeline itself |

**At the end you have:** no change can reach `main` unless the tests and the security scans pass.

## The plan

Start Claude in plan mode and type `/stage 12`.

**A good plan has:**

- Each scan run on your laptop first, then moved into the pipeline
- What each scan can and cannot see
- A deliberate attack on your own pipeline at the end

**Say no if:**

- It adds ready-made actions when a plain command does the job
- It gives the robot permission to write
- It lets a failing scan pass "for now"

## Build

The `test` job is given. **Write** a job called `scan`:

| Command | Finds |
| --- | --- |
| `docker run --rm -v "${PWD}:/repo" ghcr.io/gitleaks/gitleaks:latest git /repo` | Secrets, in every past commit too. In the pipeline, set `fetch-depth: 0` on the checkout step |
| `uv export --no-emit-project -o requirements.txt` then `uvx pip-audit -r requirements.txt` | Packages with known holes |
| `uvx zizmor .github/workflows` | Unsafe pipeline settings |

**Then write** a job called `install`, which proves that a stranger could use it:

```bash
uv build
uv tool install dist/*.whl
cd /tmp && offgrid --help
```

**Pin everything.** A tag such as `v4` can be moved to harmful code, and that has happened to popular actions. Replace each tag with its full commit id:

```powershell
gh api repos/actions/checkout/commits/v4 --jq .sha
```

In the repository settings, protect `main` so nothing merges until all three jobs pass.

**Now attack your own gate.** Open a pull request that removes `--network=none` from `LOCKS`. Watch the pipeline refuse it. Keep a screenshot for your README, then close it.

- **Why three jobs and not one:** they run at the same time, and you see at once what failed.
- **Why the pipeline has no AI in it:** GitHub's free machines are slow, and a model's answer can vary. `ScriptedModel` makes the tests quick and always the same. Real measurements run on your laptop.
- **What breaks without it:** one tired evening you remove a lock while testing, and nobody notices for a month.

## Done when

- [ ] Three green jobs, and `main` is protected
- [ ] Every action is pinned to a commit id
- [ ] A screenshot of the pipeline refusing your own attack

## Interview questions

1. What is the difference between CI and CD?
2. Why pin to a commit and not a version tag?
3. What could a bad change do that this pipeline would not catch?
