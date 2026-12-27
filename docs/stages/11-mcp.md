# Stage 11. Let other AI apps ask

| Branch | Time | Files | Tests |
| --- | --- | --- | --- |
| `11-mcp` | 1.5 h | `mcp_server.py` | `tests/test_11_mcp.py` |

**At the end you have:** Claude Code can look up a price through a standard plug, and can change nothing.

## The plan

Start Claude in plan mode and type `/stage 11`.

**A good plan has:**

- Which two questions other apps may ask, and which they may not
- A reminder to use fake bills only

**Say no if:**

- It offers a tool that writes or approves
- It imports `FastMCP`

## Build

**Idea:** MCP is a standard plug between AI apps and tools. Write a small server once, and Claude Code, VS Code and others can all ask it questions.

**Write** the two functions in `mcp_server.py`. Use fake bills only, then connect it:

```powershell
claude mcp add offgrid --env OFFGRID_PRICES=data/practice/prices.csv -- uv run python -m offgrid.mcp_server
```

Ask Claude Code: "What is the agreed price of Noo Sabun 100g?"

- **Why only reading:** any app that connects could use any tool you offer. **If you offered `approve`,** another AI could accuse your supplier.
- **The privacy trap:** Claude Code is in the cloud. Whatever it reads here leaves your laptop. Disconnect it (`claude mcp remove offgrid`) before you load real bills.

## Done when

- [ ] All 3 tests pass
- [ ] Claude Code answered a price question through it
- [ ] You disconnected it again

## Interview questions

1. What problem does MCP solve?
2. Why read only?
3. What is the privacy trap?
