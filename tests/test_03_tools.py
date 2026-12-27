from offgrid import loop

from .conftest import BILL, LINES, ScriptedModel, call, says


def use(tools, name, **arguments):
    return tools.use(call(name, **arguments))["content"]


def saved(tools):
    use(tools, "save_lines", bill_number="21719", lines=LINES, total=7960)
    return tools


def test_finds_a_price_by_spelling(price_list):
    assert price_list.search(["Safa Blck Tea 190g"])[0][0].id == "P2"


def test_finds_a_price_by_meaning_when_the_spelling_is_different(price_list):
    """Sabun is soap. No letters in common, so only the meaning can find it."""
    assert price_list.search(["Sabun"])[0][0].id == "P1"


def test_returns_three_choices_for_each_name(price_list):
    assert [len(options) for options in price_list.search(["tea", "soap"])] == [3, 3]


def test_names_are_turned_into_vectors_only_once(price_list, model):
    from offgrid.prices import PriceList

    model.embed = None  # would crash if it were called again
    assert PriceList(price_list.prices, model).vectors == price_list.vectors


def test_saving_lines_offers_prices(tools):
    answer = use(tools, "save_lines", bill_number="21719", lines=LINES, total=7960)
    assert "P1 Noor Soap 100 g" in answer and "Next: choose_prices" in answer
    assert tools.case.total == 7960


def test_a_total_that_does_not_add_up_is_questioned_once(tools):
    first = use(tools, "save_lines", bill_number="1", lines=LINES[:1], total=7960)
    assert "Did you miss a line?" in first
    again = use(tools, "save_lines", bill_number="1", lines=LINES[:1], total=7960)
    assert "Possible prices" in again


def test_only_offered_prices_can_be_chosen(tools):
    assert "choose from" in use(saved(tools), "choose_prices", price_ids=["P1", "P999"])
    assert tools.case.chosen == []


def test_every_line_needs_a_choice(tools):
    assert "2 lines need 2 ids" in use(saved(tools), "choose_prices", price_ids=["P1"])


def test_special_terms_are_shown_with_the_next_step(tools):
    answer = use(saved(tools), "choose_prices", price_ids=["P1", "P2"])
    assert "1 free with every 10" in answer and "Next: calculate for line 2" in answer


def test_cannot_finish_early(tools):
    assert use(tools, "finish").startswith("error")
    use(saved(tools), "choose_prices", price_ids=["P1", "P2"])
    assert "calculate for line 2" in use(tools, "finish")
    assert not tools.case.done


def test_finishes_when_nothing_is_left(tools):
    use(saved(tools), "choose_prices", price_ids=["P1", None])
    use(tools, "finish")
    assert tools.case.done


def test_mistakes_come_back_as_words(tools):
    assert "no tool called delete" in use(tools, "delete")
    assert use(tools, "save_lines", total=5).startswith("error")
    assert use(tools, "save_lines", bill_number="1", lines=[{"name": "x"}], total=5).startswith("error")
    bad = [LINES[0] | {"quantity": "many"}]
    assert "not a number" in use(tools, "save_lines", bill_number="1", lines=bad, total=5)


def test_works_with_the_loop(tools):
    replies = [
        says(call("save_lines", bill_number="21719", lines=LINES, total=7960)),
        says(call("choose_prices", price_ids=["P1", None])),
        says(call("finish")),
    ]
    loop.work(tools, loop.opening(tools.case.bill), ScriptedModel(*replies))
    assert tools.case.done and tools.case.bill.text == BILL
