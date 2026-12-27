from decimal import Decimal

import pytest

from offgrid import checks
from offgrid.case import Bill, Case, Line
from offgrid.prices import Price

from .conftest import BILL, LINES
from .test_03_tools import use

PRICES = {"P1": Price("P1", "Soap", Decimal(80), ""), "P2": Price("P2", "Tea", Decimal(350), "1 free with every 10")}


def line(name="soap", quantity=10, unit=80, total=800):
    return Line(name, Decimal(quantity), Decimal(unit), Decimal(total))


def case(*lines, chosen=None, received=None, worked=None, total=None, number="1", id="b"):
    return Case(
        Bill(id, "", received),
        number=number,
        lines=list(lines),
        total=Decimal(total if total is not None else sum(x.line_total for x in lines)),
        chosen=chosen or ["P1"] * len(lines),
        worked=worked or {},
    )


def kinds(one):
    return [(f.kind, f.line) for f in checks.findings(one, PRICES)]


def test_a_fair_bill_has_no_problems():
    assert kinds(case(line())) == []


@pytest.mark.parametrize(
    ("bad", "problem"),
    [
        ({"name": "Gold bar"}, "'Gold bar' is not on the bill"),
        ({"quantity": 13}, "the number 13 is not on the bill"),
        ({"line_total": 961}, "the number 961 is not on the bill"),
    ],
)
def test_the_model_cannot_save_what_the_bill_does_not_say(tools, bad, problem):
    answer = use(tools, "save_lines", bill_number="1", lines=[LINES[0] | bad, LINES[1]], total=7960)
    assert problem in answer
    assert tools.case.lines == []


def test_numbers_with_commas_are_understood():
    assert Decimal(7960) in checks.numbers_in(BILL)


def test_price_above_the_agreement():
    found = checks.findings(case(line(unit=90, total=900)), PRICES)[0]
    assert (found.kind, found.charged, found.expected) == ("wrong_price", 900, 800)


def test_terms_that_were_not_applied():
    tea = line("tea", 11, 350, 3850)
    assert kinds(case(tea, chosen=["P2"], worked={1: Decimal(3500)})) == [("wrong_price", 1)]
    fair = line("tea", 11, 350, 3500)
    assert kinds(case(fair, chosen=["P2"], worked={1: Decimal(3500)})) == []


def test_a_line_that_is_multiplied_wrongly():
    assert kinds(case(line(total=850))) == [("wrong_sum", 1)]


def test_a_total_above_the_sum_of_its_lines():
    assert kinds(case(line(), total=900)) == [("wrong_sum", 0)]


def test_the_same_item_twice():
    assert kinds(case(line(), line())) == [("billed_twice", 2)]


def test_goods_that_never_arrived():
    found = checks.findings(case(line(), received={"soap": Decimal(8)}), PRICES)[0]
    assert (found.kind, found.expected) == ("not_delivered", 640)
    assert kinds(case(line(), received={})) == [("not_delivered", 1)]
    assert kinds(case(line(), received={"soap": Decimal(10)})) == []


def test_an_unknown_item_becomes_a_question_and_never_disappears():
    """A trick that makes the model answer "no match" must not make a line vanish."""
    assert kinds(case(line(), chosen=[None])) == [("unknown_item", 1)]


def test_the_same_bill_sent_again():
    found = checks.repeated_bills([case(line(), id="a", number="77"), case(line(), id="b", number=" 77")])
    assert [(f.bill, f.kind) for f in found] == [("b", "repeated_bill")]
