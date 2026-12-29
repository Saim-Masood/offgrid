"""A second, read-only door: other AI programs may look up prices and waiting problems.

Used by:        an MCP client such as Claude Code. MCP is a common plug between AI programs and tools.
Start reading:  the two functions with @server.tool(). There is no tool to approve, and that is on purpose.
The idea:       a shop window. You can look in, but not reach in.
"""

import os

from mcp.server import MCPServer

from . import approval, config, journal, prices
from .model import Ollama

server = MCPServer("offgrid", instructions="Look up agreed prices and problems found on bills. Read only.")


@server.tool()
def search_prices(name: str) -> str:
    """The three agreed prices that best match an item name, however it is spelled."""
    price_list = prices.PriceList(prices.load(os.environ["OFFGRID_PRICES"]), Ollama())
    return "\n".join(f"{p.id} {p.name}: Rs {p.price} {p.terms}".strip() for p in price_list.search([name])[0])


@server.tool()
def waiting_findings() -> str:
    """Problems on bills that are waiting for a person. Only a person can approve them."""
    rows = [
        f"{f['bill']} line {f['line']}: {f['why']}. Charged Rs {f['charged']}, should be Rs {f['expected']}."
        for _, f, _ in approval.waiting(journal.connect())
    ]
    return "\n".join(rows) or "Nothing is waiting."


if __name__ == "__main__":
    config.check_private()  # this door does not go through cli.main
    server.run()
