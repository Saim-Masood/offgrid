import re
from dataclasses import asdict, dataclass
from decimal import Decimal

from .case import money


@dataclass(frozen=True)
class Finding:
    bill: str
    line: int  # 0 means the whole bill
    kind: str
    charged: Decimal
    expected: Decimal
    why: str

    def as_dict(self):
        return {k: str(v) if isinstance(v, Decimal) else v for k, v in asdict(self).items()}


def numbers_in(text):
    return {money(n) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}


def misread(text, lines):
    """What the model claims to have read, but the bill does not say.

    For each line, a name that is not in the bill's text is a problem ("line 1: ... is not on the bill").
    So is a quantity, unit price or total that is not in numbers_in(text). Return them as a list.
    """
    return []  # STAGE 5: for now everything the model says is believed


def check_line(case, n, price):
    """The most serious problem with one line's price, or None. Return the first that fits:

    1. price is None: "unknown_item", expected = what was charged. It is a question for a person.
    2. unit_price above price.price: "wrong_price". Expected is case.worked[n] if there is one,
       otherwise quantity x price.price.
    3. The price has terms and line_total is above case.worked[n]: "wrong_price".
    4. No terms and line_total is above quantity x unit_price: "wrong_sum".
    """
    raise NotImplementedError("stage 5")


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
    raise NotImplementedError("stage 5")


def repeated_bills(cases):
    """The same bill number sent more than once: "repeated_bill", line 0, expected 0.

    Compare with plain(), so " 77" and "77" are the same. The first bill is fine; later ones are not.
    """
    raise NotImplementedError("stage 5")
