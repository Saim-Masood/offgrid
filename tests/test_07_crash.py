import os
import subprocess
import sys

import pytest

from offgrid import cli, journal, loop
from offgrid.case import Bill

from .conftest import BILL, GOOD_RUN, ROOT, ScriptedModel

THE_BILL = Bill("bill-1", BILL)


class PowerCut(Exception):
    pass


def check(price_list, model):
    return cli.check_bill(THE_BILL, price_list, model, journal.connect())


def test_a_finished_bill_is_not_done_again(price_list, no_docker):
    check(price_list, ScriptedModel(*GOOD_RUN))
    model = ScriptedModel()
    case, _ = check(price_list, model)
    assert case.done and model.asked == []


@pytest.mark.parametrize("saves_before_the_cut", range(1, 9))
def test_a_power_cut_after_any_step_loses_nothing(price_list, no_docker, monkeypatch, saves_before_the_cut):
    straight, _ = cli.check_bill(Bill("other", BILL), price_list, ScriptedModel(*GOOD_RUN), journal.connect())
    db = journal.connect()
    db.execute("DELETE FROM steps")
    db.commit()

    real_save, count = journal.Journal.save, 0

    def save(self, messages, **info):
        nonlocal count
        real_save(self, messages, **info)
        count += 1
        if count == saves_before_the_cut:
            raise PowerCut

    model = ScriptedModel(*GOOD_RUN)
    monkeypatch.setattr(journal.Journal, "save", save)
    with pytest.raises(PowerCut):
        check(price_list, model)
    monkeypatch.setattr(journal.Journal, "save", real_save)

    case, _ = check(price_list, model)
    assert case.as_dict() == straight.as_dict()
    assert len(model.asked) == 4  # no question was asked twice


def test_survives_the_process_really_dying(tmp_path):
    """os._exit stops Python at once, like pulling the plug: nothing gets tidied up."""
    script = """
import os
from offgrid import journal
from offgrid.case import Bill, Case
log = journal.Journal(journal.connect(), "run", Case(Bill("b", "")))
log.save([{"role": "user", "content": "kept"}], kind="start")
os._exit(1)
"""
    env = os.environ | {"OFFGRID_WORK": str(tmp_path / "work"), "PYTHONPATH": str(ROOT / "src")}
    subprocess.run([sys.executable, "-c", script], env=env)
    from offgrid.case import Case

    kept = journal.Journal(journal.connect(), "run", Case(THE_BILL)).load()
    assert kept == [{"role": "user", "content": "kept"}]


def test_a_changed_bill_or_model_is_a_new_run(price_list, monkeypatch):
    first = journal.run_id(loop.opening(THE_BILL), price_list.prices)
    assert first != journal.run_id(loop.opening(Bill("x", BILL + " ")), price_list.prices)
    assert first != journal.run_id(loop.opening(THE_BILL), price_list.prices[1:])
    monkeypatch.setattr("offgrid.config.MODEL", "other")
    assert first != journal.run_id(loop.opening(THE_BILL), price_list.prices)
