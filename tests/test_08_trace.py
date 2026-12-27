from offgrid import cli, journal, trace

from .conftest import GOOD_RUN, ScriptedModel, says
from .test_07_crash import THE_BILL


def test_shows_each_step_and_where_the_time_went(price_list, no_docker):
    db = journal.connect()
    _, run = cli.check_bill(THE_BILL, price_list, ScriptedModel(says(content="Hmm."), *GOOD_RUN), db)
    text = trace.timeline(db, run)
    order = [
        text.index(word)
        for word in ("Hmm.", "calls save_lines", "calls choose_prices", "calls calculate", "calls finish")
    ]
    assert order == sorted(order)
    assert "read 100 (80 from cache), wrote 20" in text
    assert "model time: 8s" in text  # five replies of 1.5 seconds


def test_an_unknown_run_is_empty():
    assert trace.timeline(journal.connect(), "nothing") == "model time: 0s"
