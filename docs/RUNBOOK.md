# Runbook

For the person who has Offgrid when nobody can help. One page.

## Every week

```powershell
$env:OFFGRID_WORK="private/work"
offgrid open private/bills --prices private/prices.csv
```

The page opens in your browser. **Add a bill** takes a photo or PDF. Press **Check**, then decide about each problem. Leave the PowerShell window open. The same without the page: `offgrid check` with the same words, then `offgrid review`.

To try it first with sample bills: `offgrid open`, nothing else.

1. Read the list of products. Is each item matched to the **right product**? Offgrid cannot notice a wrong match. You can.
2. Red words, "Charged less than agreed", are a sign of a wrong product. The letter is `private/work/report.md`.

Check anything marked `NOT FINISHED` by hand.

## Install, update, go back

| Job | Command |
| --- | --- |
| Install | `uv tool install git+https://github.com/Saim-Masood/offgrid`, then `offgrid doctor --fix` |
| Update | `uv tool upgrade offgrid`, then `offgrid doctor --fix` to renew the sandbox |
| Go back | `uv tool install --force git+https://github.com/Saim-Masood/offgrid@v1.0.0` |
| Back up | Copy the `private` folder to a USB stick. It also holds your decisions |

**Before a long run:** close the browser. The model needs 4 GB and Docker up to 2 GB.

## Send a change to GitHub

`build-offgrid` is protected, so a direct push is refused. Use a branch of its own:

```text
git switch -c short-name
git push -u origin short-name
gh pr create --base build-offgrid --fill
gh pr checks --watch
gh pr merge --merge --delete-branch
```

Merge only when `test`, `scan` and `install` are green.

## When something goes wrong

| You see | Do this |
| --- | --- |
| The power went | Run the same command again. It carries on |
| `no answer from Ollama` | Start Ollama. Run the same command again |
| `Docker is not ready` | Start Docker Desktop, wait a minute, run `offgrid doctor --fix`, then run again |
| `NOT FINISHED, check it yourself` | Check that bill by hand. Running it again gives the same answer |
| `CANNOT BE OPENED` | The file is broken, or not a real PDF or photo. Check that bill by hand and ask for a new copy |
| You want to know why it said that | Press **What it did**. "Close call" means: check that product yourself |
| A number looks wrong on a photo | Trust the paper. Take a new photo in better light |
| `Refused: ... is not this computer` | Someone changed a setting. Bills would have left the laptop. Remove `OFFGRID_OLLAMA` |

## Never

- Never put real bills anywhere but `private/`.
- Never open Claude Code or another cloud AI in a folder with real bills.
