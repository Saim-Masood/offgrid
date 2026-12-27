from mcp.server import MCPServer

server = MCPServer("offgrid", instructions="Look up agreed prices and problems found on bills. Read only.")


@server.tool()
def search_prices(name: str) -> str:
    """The three agreed prices that best match an item name, however it is spelled."""
    raise NotImplementedError("stage 11")


@server.tool()
def waiting_findings() -> str:
    """Problems on bills that are waiting for a person. Only a person can approve them."""
    raise NotImplementedError("stage 11")


if __name__ == "__main__":
    server.run()
