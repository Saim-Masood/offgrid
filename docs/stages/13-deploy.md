# Stage 13. Put it in someone else's hands

| Branch | Time | Files | Tests |
| --- | --- | --- | --- |
| `13-deploy` | 5 h | `.github/workflows/release.yml`, `site/index.html`, `docs/RUNBOOK.md`, `README.md` | a stranger installs it |

**At the end you have:** a versioned release, a public page, and Offgrid running on a computer that is not yours.

**Deployed means something different here.** A website is deployed to a server. Offgrid must run where the bills are, so you deploy it to the user's laptop. Big companies do the same when customers will not let their data leave. Say that in interviews.

## The plan

Start Claude in plan mode and type `/stage 13`.

**A good plan has:**

- Release, page, runbook and handover as four separate pull requests
- How to go back to the version before
- The numbers for the page taken from `docs/RESULTS.md`, never typed from memory

**Say no if:**

- It puts Offgrid on a cloud server, or adds a paid service
- It puts a real bill on the public page
- It writes a README with claims you did not measure

## Build

### 1. A release made by the pipeline

**Write** `.github/workflows/release.yml`. It should start only when you push a tag like `v1.0.0`, run the tests again, then:

```bash
uv build
gh release create "$GITHUB_REF_NAME" dist/* --generate-notes
```

It needs `permissions: contents: write`, on this one job only, and `GH_TOKEN: ${{ github.token }}` in its `env`. Then:

```powershell
git tag v1.0.0; git push --tags
```

- **Why the robot builds it and not you:** a release from your laptop could contain a change you never committed.
- **Going back:** `uv tool install git+https://github.com/<you>/offgrid@v1.0.0` installs any older version. **Try it before you need it.**

### 2. A page a recruiter can open

Offgrid runs without the internet, so nobody can try it in a browser. Show it instead. Let Claude write `site/index.html`, one plain file: the problem, your results table, one practice bill, and the steps from `offgrid trace`. Publish it free with GitHub Pages.

### 3. A runbook

**Write** `docs/RUNBOOK.md`, one page for the person who has Offgrid when you are asleep: how to install, update, go back a version, back up `private/`, and the five problems from the "What can fail" table with what to do. **Test it by breaking each one.**

### 4. The handover

Give a friend your README and nothing else. **Watch, stay silent, and write down every place they get stuck.** Fix the README, not the friend. Then finish it, and record two minutes with the Wi-Fi off.

### 5. One real shop

1. Ask the owner: "How do you check bills today? When did a wrong one last cost you?" **Listen more than you talk.**
2. Ask to photograph 20 old bills. Put them in `private/`. Close Claude Code.
3. Check them by hand first, and write down the answers. Then run Offgrid with `$env:OFFGRID_WORK="private/work"`.
4. Show the owner. Write down what they ignored, what confused them, and what they asked for.

That page is your first forward deployed engineering case study.

## Done when

- [ ] `v1.0.0` was built and published by the pipeline
- [ ] You went back to an older version and forward again
- [ ] The page is public, with only measured numbers
- [ ] Someone installed it without your help
- [ ] No `[bracket]` is left in the README

## Interview questions

1. How do you deploy something that must not touch the internet?
2. A release is bad. What do you do in the first five minutes?
3. What did the shop owner say that surprised you?
