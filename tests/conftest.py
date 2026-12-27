import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

from offgrid import config, prices, sandbox
from offgrid.case import Bill, Case, plain
from offgrid.model import Reply
from offgrid.tools import Tools

BILL = """Supplier: Noor Traders
Bill no: 21719

12 pcs Noor Sabun 100g @ 80 = 960
22 pcs Safa Black Tea 190 g @ 350 = 7,000
TOTAL  7,960"""
LINES = [
    {"name": "Noor Sabun 100g", "quantity": 12, "unit_price": 80, "line_total": 960},
    {"name": "Safa Black Tea 190 g", "quantity": 22, "unit_price": 350, "line_total": 7000},
]
ROWS = [
    ("P1", "Noor Soap 100 g", "80", ""),
    ("P2", "Safa Black Tea 190 g", "350", "1 free with every 10"),
    ("P3", "Noor Sugar 1 kg", "150", ""),
    ("P4", "Safa Milk 1 L", "300", ""),
]


def call(name, **arguments):
    return {"function": {"name": name, "arguments": arguments}}


def says(*calls, content=""):
    message = {"role": "assistant", "content": content}
    return message | {"tool_calls": list(calls)} if calls else message


GOOD_RUN = [
    says(call("save_lines", bill_number="21719", lines=LINES, total=7960)),
    says(call("choose_prices", price_ids=["P1", "P2"])),
    says(call("calculate", line=2, code="print((quantity - quantity // 11) * price)")),
    says(call("finish")),
]


class ScriptedModel:
    """Stands in for the real model: gives prepared replies, so tests are fast and always the same."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.asked = []

    def chat(self, messages, tools=None, schema=None):
        self.asked.append(json.loads(json.dumps(messages)))
        return Reply(self.replies.pop(0), 100, 80, 20, 1.5)

    def embed(self, texts):
        """Two numbers a real model might give: "soap or not" and "everything else"."""
        return [[1.0, 0.0] if "soap" in plain(t) or "sabun" in plain(t) else [0.0, 1.0] for t in texts]


@pytest.fixture(autouse=True)
def own_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "WORK", tmp_path / "work")


@pytest.fixture
def model():
    return ScriptedModel(*GOOD_RUN)


@pytest.fixture
def prices_file(tmp_path):
    path = tmp_path / "prices.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([("id", "name", "price", "terms"), *ROWS])
    return path


@pytest.fixture
def price_list(prices_file, model):
    return prices.PriceList(prices.load(prices_file), model)


@pytest.fixture
def tools(price_list):
    return Tools(Case(Bill("bill-1", BILL)), price_list)


@pytest.fixture
def no_docker(monkeypatch):
    """Run the tests' own harmless code without a container. Model-written code never goes here."""

    def run(code, stdin=b""):
        done = subprocess.run([sys.executable, "-I", "-c", code], input=stdin, capture_output=True)
        if done.returncode:
            raise sandbox.SandboxError(done.stderr.decode()[-300:])
        return done.stdout

    monkeypatch.setattr(sandbox, "run", run)


ROOT = Path(__file__).parent.parent
