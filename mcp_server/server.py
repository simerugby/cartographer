"""Cartographer custom MCP server (D2) — exposes the citation/why tools over stdio.

Run standalone:  cartographer/.venv/Scripts/python.exe mcp_server/server.py
The ADK agent connects to this via an MCPToolset (see toolset.py). All tools are deterministic
(no LLM, no network) — they resolve from the pinned Werkzeug fixture.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mcp.server.fastmcp import FastMCP  # noqa: E402  — the installed `mcp` pip package

from mcp_server import tools  # noqa: E402

app = FastMCP("cartographer")

# Register the grounding/why tools. The agent acts across these (course D2).
app.add_tool(tools.list_symbols)
app.add_tool(tools.get_source_span)
app.add_tool(tools.verify_claim)
app.add_tool(tools.git_blame_why)


if __name__ == "__main__":
    app.run("stdio")
