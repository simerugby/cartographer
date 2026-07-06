"""Cartographer custom MCP server (course concept D2).

Directory is `mcp_server/`, NOT `mcp/` (SPEC §11), to avoid shadowing the installed `mcp` pip
package — see decision-log D-07. Exposes the grounding/citation engine (`agent/index.py`) as MCP
tools the ADK agent acts across: get_source_span, git_blame_why, verify_claim, list_symbols.
"""
