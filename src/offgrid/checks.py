"""The part that decides. Ordinary sums and comparisons, no AI, so the same bill always gives the same answer.

Used by:        tools.py (misread: did the model invent something?), cli.py and server.py (findings).
Start reading:  findings(), which asks check_line() about each line. misread() is the guard before that.
The idea:       "the model reads, the code decides". Never ask a language model whether 12 x 480 is 5,760.
"""

import re
from dataclasses import asdict, dataclass
from decimal import Decimal

from .case import money, plain


@dataclass(frozen=True)
class Finding:
    """One possible mistake. It is written once and never changed, so what a person approves stays the same."""

    bill: str
    line: int  # 0 means the whole bill
    kind: str
    charged: Decimal
    expected: Decimal
    why: str

    def as_dict(self):
        """As plain text, ready for JSON. Amounts become words, because JSON numbers would lose exactness."""
        return {k: str(v) if isinstance(v, Decimal) else v for k, v in asdict(self).items()}


def numbers_in(text):
    """All amounts in a text: "24 pcs @ 1,200" gives 24 and 1200."""
    return {money(n) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}


def places(text, lines):
    """For each line, the parts of the bill it can stand on: a list of (first row, row after the last).

    A part starts at a row with the line's name, and ends before the next row that names any item.
    The list is empty if no single row holds the name.
    """
    rows, names = [plain(row) for row in text.splitlines()], [plain(line.name) for line in lines]
    starts = [i for i, row in enumerate(rows) if any(name and name in row for name in names)]
    parts = list(zip(starts, [*starts, len(rows)][1:], strict=True))
    return [[(start, end) for start, end in parts if name and name in rows[start]] for name in names]


def misread(text, lines):
    """What the model claims to have read, but the bill does not say. Returns a list of problems.

    A name must be on the bill. The quantity, unit price and total must stand beside that name: a number
    from another line would hide a mistake. If a name runs over two rows, anywhere on the bill is enough.
    """
    on_bill, words, rows, problems = numbers_in(text), plain(text), text.splitlines(), []
    for n, (line, parts) in enumerate(zip(lines, places(text, lines), strict=True), 1):
        name, numbers = plain(line.name), (line.quantity, line.unit_price, line.line_total)
        if not name or name not in words:
            problems.append(f"line {n}: {line.name!r} is not on the bill")
        near = [numbers_in("\n".join(rows[start:end])) for start, end in parts] or [on_bill]
        for number in min(([x for x in numbers if x not in part] for part in near), key=len):
            where = f"beside {line.name!r}" if number in on_bill else "on the bill"
            problems.append(f"line {n}: the number {number} is not {where}")
    return problems


def check_line(case, n, price):
    """The most serious problem with one line's price, or None. Return the first that fits:

    1. price is None: "unknown_item", expected = what was charged. It is a question for a person.
    2. unit_price above price.price: "wrong_price". Expected is case.worked[n] if there is one,
       otherwise quantity x price.price.
    3. The price has terms and line_total is above case.worked[n]: "wrong_price".
    4. No terms and line_total is above quantity x unit_price: "wrong_sum".
    """
    line, unknown = case.lines[n - 1], price is None
    fair = line.line_total if unknown else case.worked.get(n, line.quantity * price.price)
    sum_of_line = line.quantity * line.unit_price

    def problem(kind, expected, why):
        return Finding(case.bill.id, n, kind, line.line_total, expected, why)

    if unknown:
        return problem("unknown_item", fair, f"{line.name!r} is not on the price list")
    if line.unit_price > price.price:
        why = f"charged {line.unit_price} each, agreed {price.price} for {price.name}"
        return problem("wrong_price", fair, why)
    if price.terms and line.line_total > fair:
        return problem("wrong_price", fair, f"agreed terms not applied: {price.terms} on {price.name}")
    if not price.terms and line.line_total > sum_of_line:
        why = f"{line.quantity} x {line.unit_price} is {sum_of_line}"
        return problem("wrong_sum", sum_of_line, why)
    return None


def findings(case, price_by_id):
    """Every problem on one bill. Plain arithmetic: the model has no say here.

    For each line, numbered from 1:
    1. check_line(case, n, price_by_id.get(the chosen id)).
    2. The same item (chosen id, or plain name) with the same quantity as an earlier line:
       "billed_twice", expected 0.
    3. If the shop counted the goods (bill.received is not None) and got fewer than billed:
       "not_delivered", expected = received x unit_price. A name that is missing means 0 arrived.
    Then for the whole bill, line 0: a total above the sum of the lines is "wrong_sum".
    """
    found, seen, bill = [], set(), case.bill
    for n, (line, chosen) in enumerate(zip(case.lines, case.chosen, strict=True), 1):
        if problem := check_line(case, n, price_by_id.get(chosen)):
            found.append(problem)
        item = (chosen or plain(line.name), line.quantity)
        if item in seen:
            why = f"{line.name!r} is on the bill twice"
            found.append(Finding(bill.id, n, "billed_twice", line.line_total, Decimal(0), why))
        seen.add(item)
        if bill.received is not None:
            arrived = bill.received.get(plain(line.name), Decimal(0))
            if arrived < line.quantity:
                why = f"billed {line.quantity}, received {arrived}"
                fair = arrived * line.unit_price
                found.append(Finding(bill.id, n, "not_delivered", line.line_total, fair, why))
    added = sum(line.line_total for line in case.lines)
    if case.total > added:
        why = f"the lines add up to {added}"
        found.append(Finding(bill.id, 0, "wrong_sum", case.total, added, why))
    return found


def repeated_bills(cases):
    """The same bill number sent more than once: "repeated_bill", line 0, expected 0.

    Compare with plain(), so " 77" and "77" are the same. The first bill is fine; later ones are not.
    """
    found, first = [], {}
    for case in cases:
        number = plain(case.number)
        if number and number in first:
            why = f"bill number {case.number!r} was already sent as {first[number]}"
            found.append(Finding(case.bill.id, 0, "repeated_bill", case.total, Decimal(0), why))
        first.setdefault(number, case.bill.id)
    return found
