"""No AI at all: four patterns for four known suppliers, and matching by spelling.

Used by:        evals/run.py, as the way called "script".
Start reading:  read() turns one bill into a Case, find() then uses the same checks as the real program.
The idea:       the opponent to beat. If the agent cannot beat this, the AI is not earning its place.
"""

import re

from offgrid import checks
from offgrid.case import Case, Line, money
from offgrid.prices import by_spelling

N = r"([\d,]+(?:\.\d+)?)"
LAYOUTS = [
    re.compile(rf"^\d+\) (?P<name>.+?) \| qty {N} \| rate {N} \| amt {N}$", re.M),
    re.compile(rf"^{N} pcs (?P<name>.+?) @ {N} = {N}$", re.M),
    re.compile(rf"^(?P<name>\S.*?)\n\s+Qty: {N}\s+Rate: {N}/-\s+Rs {N}/-$", re.M),
    re.compile(rf"^(?P<name>\S.*?) {{2,}}{N}\s+{N}\s+{N}$", re.M),
]


def read(bill, prices):
    """Find the layout that fits, and take the numbers out of it. An unknown layout gives an empty case."""
    case = Case(bill)
    layout = next((x for x in LAYOUTS if x.search(bill.text)), None)
    for match in layout.finditer(bill.text) if layout else ():
        name = match["name"]
        numbers = [money(g) for i, g in enumerate(match.groups(), 1) if i != layout.groupindex["name"]]
        case.lines.append(Line(name.strip(), *numbers))
        best = by_spelling(name, prices)[0]
        case.chosen.append(best.id)
        case.worked[len(case.lines)] = numbers[2]  # it cannot read special terms, so it trusts the bill
    case.number = re.search(r"Bill no: (\S+)", bill.text)[1]
    if case.lines:
        case.total = money(re.search(rf"TOTAL\s+{N}", bill.text)[1])
    return case


def find(bills, prices):
    """The same checks as the real program, so that only the reading differs."""
    cases = [read(bill, prices) for bill in bills]
    by_id = {p.id: p for p in prices}
    return [f for case in cases for f in checks.findings(case, by_id)] + checks.repeated_bills(cases)
