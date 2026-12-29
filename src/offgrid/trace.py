"""Tells the story of one check from the journal: who said what, and how long it took.

Used by:        cli.py (offgrid trace) and server.py (the steps on the page).
Start reading:  timeline() for the terminal, steps() for the page.
The idea:       the camera in the shop. It changes nothing, but afterwards you can see what happened.
"""

import json


def describe(message):
    """One message in a few words: the tools it called, or the start of its text."""
    calls = [call["function"]["name"] for call in message.get("tool_calls") or []]
    return "calls " + ", ".join(calls) if calls else message["content"].strip().split("\n")[0][:90]


def steps(db, run):
    """Every message of one run after the rules, with what it cost. The page tells the story from this."""
    told = []
    for messages, info in db.execute("SELECT messages, info FROM steps WHERE run = ? ORDER BY n", (run,)):
        cost = {k: v for k, v in json.loads(info).items() if k != "kind"}
        for message in json.loads(messages):
            if message["role"] != "system":
                calls = [call["function"] for call in message.get("tool_calls") or []]
                told.append({"who": message["role"], "said": message["content"], "calls": calls, **cost})
    return told


def timeline(db, run):
    """What happened in one run, step by step, and where the time went.

    1. One row per message: step number, role, describe(message).
    2. After each step with kind "model": seconds, and "read 100 (80 from cache), wrote 20".
    3. Last row: "model time: 8s", all the seconds added up.
    """
    rows, total = [], 0
    for n, messages, info in db.execute("SELECT n, messages, info FROM steps WHERE run = ? ORDER BY n", (run,)):
        rows += [f"{n:>2}  {m['role']:<9}  {describe(m)}" for m in json.loads(messages)]
        info = json.loads(info)
        if info["kind"] == "model":
            total += info["seconds"]
            tokens = f"read {info['read']} ({info['cached']} from cache), wrote {info['written']}"
            rows.append(f"    {info['seconds']:.0f}s, {tokens}")
    return "\n".join([*rows, f"model time: {total:.0f}s"])
