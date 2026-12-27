# Offgrid

**Finds mistakes in a shop's supplier bills with an AI agent that needs no internet.** Bills never leave the laptop.

<!-- Replace every [bracket] with your own words and your own measured numbers. Delete this line when none are left. -->

[One short screen recording: Wi-Fi off, check a bill, approve a finding.]

## The problem

[Two sentences about the real shop you spoke to. What do wrong bills cost them, and why not use a cloud AI?]

## Results

Measured once on [date], on a laptop with an Intel i5-8365U, 16 GB of memory and no graphics card. The test set has 100 planted mistakes in 80 bills. Model: `qwen3.5:4b`.

| Way | Mistakes caught | False alarms | Caught on 20 bills with an attack | Time per bill |
| --- | --- | --- | --- | --- |
| Plain script, no AI | [ ] | [ ] | [ ] | [ ] |
| Model alone | [ ] | [ ] | [ ] | [ ] |
| Model in my harness | [ ] | [ ] | [ ] | [ ] |

[What surprised you. What the numbers do not prove: the bills are generated, and the real shop's bills were ...]

## How it works

[Your diagram from docs/ARCHITECTURE.md, and three sentences.]

## Install

Needs [Ollama](https://ollama.com), Docker Desktop and [uv](https://docs.astral.sh/uv/).

```bash
uv tool install git+https://github.com/[you]/offgrid && offgrid doctor --fix
offgrid check my-bills --prices my-prices.csv
offgrid review
```

## Limits

[What it gets wrong. What a person must still check.]
