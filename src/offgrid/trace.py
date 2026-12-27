def describe(message):
    calls = [call["function"]["name"] for call in message.get("tool_calls") or []]
    return "calls " + ", ".join(calls) if calls else message["content"].strip().split("\n")[0][:90]


def timeline(db, run):
    """What happened in one run, step by step, and where the time went.

    1. One row per message: step number, role, describe(message).
    2. After each step with kind "model": seconds, and "read 100 (80 from cache), wrote 20".
    3. Last row: "model time: 8s", all the seconds added up.
    """
    raise NotImplementedError("stage 8")
