"""MCP tool implementations — pure, deterministic, JSON-able. Backed by agent/index.py.

These are the functions the FastMCP server (server.py) exposes and the ADK agent acts across.
They never call an LLM or the network; everything resolves from the pinned Werkzeug fixture, so
the tool layer is the denial-of-wallet-safe, offline-testable backbone of the agent.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.index import WerkzeugIndex  # noqa: E402

_INDEX: WerkzeugIndex | None = None


def _index() -> WerkzeugIndex:
    global _INDEX
    if _INDEX is None:
        _INDEX = WerkzeugIndex.load()
    return _INDEX


def list_symbols(path: str) -> dict:
    """List the indexed symbols (functions/classes) in a cited module."""
    return {"path": path, "symbols": _index().symbols(path)}


def get_source_span(path: str, symbol: str) -> dict:
    """Resolve a symbol to its exact file:line citation + source, or REFUSE (grounded=False)."""
    cite = _index().get_source_span(path, symbol)
    if cite is None:
        return {
            "grounded": False,
            "citation": None,
            "refused_reason": f"no static source span for '{symbol}' in {path} "
                              "(unknown or runtime-generated — refusing rather than fabricating)",
        }
    return {"grounded": True, "citation": cite.ref, "start": cite.start, "end": cite.end,
            "source": cite.source}


def verify_claim(path: str, symbol: str, evidence: list[str]) -> dict:
    """Deterministic grounding gate over the cited span (authoritative for rejection)."""
    v = _index().verify_claim(path, symbol, evidence)
    return {"decision": v.decision, "reason": v.reason, "citation": v.citation}


def git_blame_why(path: str) -> dict:
    """The deciding PR/issue thread for a module, or {decided: False} if none is recorded."""
    t = _index().git_blame_why(path)
    if t is None:
        return {"decided": False, "path": path,
                "reason": "no recorded design decision for this module"}
    return {
        "decided": True, "path": path, "ref": t["ref"], "type": t["type"],
        "title": t["title"], "url": t["url"], "markers": t["markers"],
        "n_comments": t["n_comments"],
    }
