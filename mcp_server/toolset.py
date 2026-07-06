"""ADK MCPToolset wiring (course D2): the agent acts across our custom MCP server over stdio.

Used by the ADK Workflow agent (Phase 4). Spawns `server.py` with the same interpreter so the
agent's tool calls hit the deterministic citation/why tools.
"""
from __future__ import annotations

import sys
from pathlib import Path

from google.adk.tools.mcp_tool.mcp_session_manager import (
    StdioConnectionParams,
    StdioServerParameters,
)
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset

_SERVER = str(Path(__file__).resolve().parent / "server.py")


def get_cartographer_toolset() -> MCPToolset:
    """Build the MCPToolset that connects the agent to our custom MCP server (stdio)."""
    return MCPToolset(
        connection_params=StdioConnectionParams(
            server_params=StdioServerParameters(command=sys.executable, args=[_SERVER]),
        )
    )
