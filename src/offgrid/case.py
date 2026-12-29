"""The words everybody here uses: a Bill, its Lines, and the Case, which is all we know about one bill so far.

Used by:        almost every other file. It uses no other file itself.
Start reading:  Case. The tools fill it in step by step, and the journal saves it after every step.
The idea:       a folder on a desk. Each worker adds one page, and the next one starts from what is inside.
Why Decimal:    0.1 + 0.2 is not exactly 0.3 with normal computer numbers. With money it has to be.
"""

import re
from dataclasses import asdict, dataclass, field
from decimal import Decimal, InvalidOperation


def money(value):
    """Turn 1200, "1,200" or 1200.0 into the exact Decimal 1200. Floats would lose paisas."""
    try:
        number = Decimal(str(value).replace(",", "").strip())
    except InvalidOperation:
        raise ValueError(f"{value!r} is not a number") from None
    if not number.is_finite():
        raise ValueError(f"{value!r} is not a number")
    whole = number.to_integral_value()
    return whole if number == whole else number


def plain(text):
    """Lower case, with single spaces, so two spellings of the same line compare equal."""
    return re.sub(r"\s+", " ", text).strip().lower()


@dataclass
class Bill:
    """One bill as it came in: only its text, nothing is understood yet."""

    id: str
    text: str
    received: dict[str, Decimal] | None = None  # what the shop counted, by name on the bill
    from_photo: bool = False


@dataclass
class Line:
    """One row of goods, as the supplier charged it."""

    name: str
    quantity: Decimal
    unit_price: Decimal
    line_total: Decimal


@dataclass
class Case:
    """Everything known about one bill so far. The tools fill it in, step by step."""

    bill: Bill
    number: str = ""
    lines: list[Line] = field(default_factory=list)
    total: Decimal = Decimal(0)
    offered: list[list[str]] = field(default_factory=list)  # price ids shown for each line
    scores: list[list[float]] = field(default_factory=list)  # how close each offered price is
    chosen: list[str | None] = field(default_factory=list)  # price id picked for each line
    worked: dict[int, Decimal] = field(default_factory=dict)  # line number -> total after special terms
    done: bool = False

    def as_dict(self):
        """For the journal. The bill itself is left out, because its text is in the first message already."""
        state = asdict(self)
        del state["bill"]
        return state

    def restore(self, state):
        """The way back from as_dict: fill this case from what the journal kept."""
        self.number = state["number"]
        self.lines = [
            Line(x["name"], money(x["quantity"]), money(x["unit_price"]), money(x["line_total"]))
            for x in state["lines"]
        ]
        self.total = money(state["total"])
        self.offered = state["offered"]
        self.scores = state.get("scores", [])  # journals from before 28 December 2026 have none
        self.chosen = state["chosen"]
        self.worked = {int(n): money(amount) for n, amount in state["worked"].items()}
        self.done = state["done"]
