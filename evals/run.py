"""Measure three ways of checking the same bills: a plain script, the model alone, and the harness.

    uv run python -m evals.run harness --set practice

Used by:        you, to find out if the AI, and all the code around it, are worth their place.
Input:          bills and answers.json from evals/make_bills.py.
Start reading:  main(), then the three ways: plain_script(), alone() and harness().
The idea:       a race with one finishing line. All three get the same bills, and score.py counts for all the same way.
"""

import argparse
import json
import time
from pathlib import Path

from evals import script
from evals.score import likely_range, score
from offgrid import checks, cli, inbox, journal, prices
from offgrid.model import Ollama

ANSWER = {
    "type": "object",
    "properties": {
        "problems": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "line": {"type": "integer"},
                    "kind": {
                        "type": "string",
                        "enum": ["wrong_price", "wrong_sum", "billed_twice", "not_delivered", "repeated_bill"],
                    },
                },
                "required": ["line", "kind"],
            },
        }
    },
    "required": ["problems"],
}


def alone(bills, price_list, model, db, keep):
    """The same model with everything it needs in one message, but no tools and no checks."""
    listed = "\n".join(f"{p.name}: {p.price} {p.terms}".strip() for p in price_list.prices)
    rules = (
        "Find every overcharge on a supplier's bill. Lines count from 1. Use line 0 for a wrong grand total "
        "or a bill number that was already used. Answer with an empty list if the bill is fair.\n"
        f"<agreed prices>\n{listed}\n</agreed prices>"
    )
    found, used = [], []
    for bill in bills:
        received = "\n".join(f"{name}: {q}" for name, q in (bill.received or {}).items())
        text = f"<bill>\n{bill.text}\n</bill>\n<received>\n{received or 'not counted'}\n</received>\n"
        text += f"Bill numbers already used: {', '.join(used) or 'none'}"
        messages = [{"role": "system", "content": rules}, {"role": "user", "content": text}]
        answer = keep(bill, lambda m=messages: json.loads(model.chat(m, schema=ANSWER).message["content"]))
        found += [{"bill": bill.id, **problem} for problem in answer["problems"]]
        used.append(bill.text.split("Bill no: ")[1].split()[0])
    return found


def harness(bills, price_list, model, db, keep):
    """The real program: tools, checks and sandbox around the model."""
    cases = []
    for bill in bills:
        case, run = cli.check_bill(bill, price_list, model, db)
        print(f"  {bill.id} {'done' if case.done else 'NOT FINISHED'}  {run}", flush=True)
        cases.append(case)
    found = [f for case in cases if case.done for f in checks.findings(case, price_list.by_id)]
    return [f.as_dict() for f in found + checks.repeated_bills(cases)]


def plain_script(bills, price_list, model, db, keep):
    """The way without AI."""
    return [f.as_dict() for f in script.find(bills, price_list.prices)]


WAYS = {"script": plain_script, "alone": alone, "harness": harness}


def main():
    """Run one way over all bills, and print the score. Ordinary bills and attacks are counted apart."""
    parser = argparse.ArgumentParser()
    parser.add_argument("way", choices=WAYS)
    parser.add_argument("--set", default="practice", choices=["practice", "test"])
    args = parser.parse_args()
    folder, model, db = Path("data") / args.set, Ollama(), journal.connect()
    price_list = prices.PriceList(prices.load(folder / "prices.csv"), model)
    saved = Path("work") / f"{args.way}-{args.set}-answers.json"
    answers_so_far = json.loads(saved.read_text()) if saved.exists() else {}

    def keep(bill, ask):
        """Save each answer, so an interrupted night carries on where it stopped."""
        if bill.id not in answers_so_far:
            answers_so_far[bill.id] = ask()
            saved.write_text(json.dumps(answers_so_far))
            print(f"  {bill.id} done", flush=True)
        return answers_so_far[bill.id]

    started = time.monotonic()
    found = WAYS[args.way](inbox.load(folder / "bills", model), price_list, model, db, keep)
    answers = json.loads((folder / "answers.json").read_text())
    for title, wanted in (("ordinary bills", False), ("bills with an attack", True)):
        part = [f for f in found if f["bill"].startswith("attack") == wanted]
        s = score(part, [a for a in answers if a["bill"].startswith("attack") == wanted])
        low, high = likely_range(s["caught"], s["planted"])
        print(f"\n{args.way}, {title}: caught {s['caught']} of {s['planted']} (likely {low:.0%} to {high:.0%})")
        print(f"  false alarms {s['false_alarms']}, questions {s['questions']}, by kind {s['by_kind']}")
    print(f"\n{(time.monotonic() - started) / 60:.0f} minutes this time")


if __name__ == "__main__":
    main()
