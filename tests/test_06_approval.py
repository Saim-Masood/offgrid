from decimal import Decimal

import pytest

from offgrid import approval, journal
from offgrid.checks import Finding
from offgrid.tools import SPECS

SOAP = Finding("bill-1", 1, "wrong_price", Decimal(900), Decimal(800), "charged 90 each, agreed 80")


@pytest.fixture
def db():
    db = journal.connect()
    approval.propose(db, SOAP)
    return db


def test_a_finding_waits_and_is_not_in_the_report(db):
    assert [f["why"] for _, f, _ in approval.waiting(db)] == [SOAP.why]
    assert SOAP.why not in approval.report(db)


def test_only_approved_findings_reach_the_report(db):
    id, _, seen = approval.waiting(db)[0]
    approval.decide(db, id, seen, approved=True)
    assert "should be Rs 800" in approval.report(db)
    assert approval.waiting(db) == []


def test_a_rejected_finding_stays_out_even_if_found_again(db):
    id, _, seen = approval.waiting(db)[0]
    approval.decide(db, id, seen, approved=False)
    approval.propose(db, SOAP)
    assert approval.waiting(db) == []
    assert SOAP.why not in approval.report(db)


def test_checking_twice_does_not_ask_twice(db):
    approval.propose(db, SOAP)
    assert len(approval.waiting(db)) == 1


def test_a_finding_that_changed_after_you_looked_is_refused(db):
    id, _, seen = approval.waiting(db)[0]
    db.execute("UPDATE findings SET body = replace(body, '800', '8')")
    with pytest.raises(approval.ApprovalError, match="changed"):
        approval.decide(db, id, seen, approved=True)
    assert "Rs 8." not in approval.report(db)


def test_a_decision_is_final(db):
    id, _, seen = approval.waiting(db)[0]
    approval.decide(db, id, seen, approved=False)
    with pytest.raises(approval.ApprovalError, match="already"):
        approval.decide(db, id, seen, approved=True)


def test_the_model_has_no_tool_that_approves():
    names = {s["function"]["name"] for s in SPECS}
    assert names == {"save_lines", "choose_prices", "calculate", "finish"}
