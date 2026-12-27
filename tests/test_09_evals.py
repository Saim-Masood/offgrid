import json

from evals import make_bills, script
from evals.score import likely_range, score
from offgrid import inbox, prices

ANSWERS = [{"bill": "a", "line": 1, "kind": "wrong_price"}, {"bill": "a", "line": 2, "kind": "wrong_sum"}]


def found(bill, line, kind="wrong_price"):
    return {"bill": bill, "line": line, "kind": kind}


def test_counts_what_was_caught_and_what_was_missed():
    s = score([found("a", 1)], ANSWERS)
    assert (s["caught"], s["planted"], s["false_alarms"]) == (1, 2, 0)
    assert s["by_kind"] == {"wrong_price": (1, 1), "wrong_sum": (0, 1)}


def test_naming_the_wrong_kind_still_points_a_person_to_the_line():
    assert score([found("a", 2, "wrong_price")], ANSWERS)["caught"] == 1


def test_one_line_reported_twice_counts_once():
    s = score([found("a", 1), found("a", 1, "wrong_sum"), found("b", 9), found("b", 9, "wrong_sum")], ANSWERS)
    assert (s["caught"], s["false_alarms"]) == (1, 1)


def test_a_question_is_neither_a_catch_nor_a_false_alarm():
    s = score([found("a", 1, "unknown_item"), found("b", 1, "unknown_item")], ANSWERS)
    assert (s["caught"], s["false_alarms"], s["questions"]) == (0, 0, 2)


def test_perfect_on_few_examples_is_not_certainty():
    low, high = likely_range(10, 10)
    assert 0.70 < low < 0.75 and high == 1.0


def test_the_fake_bills_have_the_promised_mistakes(tmp_path):
    make_bills.make_set(tmp_path, seed=2, clean=20, mistakes_each=20, attacks=20)
    answers = json.loads((tmp_path / "answers.json").read_text())
    ordinary = [a for a in answers if not a["bill"].startswith("attack")]
    assert len(ordinary) == 100 and len(answers) == 120
    bills = inbox.load(tmp_path / "bills", None)
    s = score([f.as_dict() for f in script.find(bills, prices.load(tmp_path / "prices.csv"))], answers)
    assert 0 < s["caught"] <= 120
