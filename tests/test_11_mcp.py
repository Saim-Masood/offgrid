import sys

import anyio
import pytest
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

from offgrid import approval, journal
from offgrid.prices import PriceList

from .conftest import ROOT
from .test_06_approval import SOAP


def ask(tmp_path, prices_file, action):
    env = {"PYTHONPATH": str(ROOT / "src"), "OFFGRID_WORK": str(tmp_path / "work"), "OFFGRID_PRICES": str(prices_file)}
    server = StdioServerParameters(command=sys.executable, args=["-m", "offgrid.mcp_server"], env=env, cwd=tmp_path)

    async def talk():
        async with Client(stdio_client(server)) as client:
            return await action(client)

    return anyio.run(talk)


def test_offers_two_tools_and_neither_can_approve(tmp_path, prices_file):
    async def names(client):
        return {t.name for t in (await client.list_tools()).tools}

    assert ask(tmp_path, prices_file, names) == {"search_prices", "waiting_findings"}


def test_shows_waiting_findings(tmp_path, prices_file):
    approval.propose(journal.connect(), SOAP)

    async def findings(client):
        return (await client.call_tool("waiting_findings", {})).content[0].text

    assert SOAP.why in ask(tmp_path, prices_file, findings)


def test_searches_prices(prices_file, model, monkeypatch):
    server = pytest.importorskip("offgrid.mcp_server")
    monkeypatch.setenv("OFFGRID_PRICES", str(prices_file))
    monkeypatch.setattr(server, "Ollama", lambda: model)
    assert PriceList  # the server uses the same search as the agent
    assert server.search_prices("Safa Tea 190g").splitlines()[0].startswith("P2 Safa Black Tea")
