"""Executable spec for the custom MCP server (binds specs/mcp_tools.feature). Network-free.

Tests the deterministic tool functions directly AND exercises the FastMCP server in-process
(list_tools + a call_tool round-trip through the MCP machinery), so no subprocess/stdio is needed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import anyio
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mcp_server import tools  # noqa: E402
from mcp_server.server import app  # noqa: E402

scenarios("../specs/mcp_tools.feature")

KNOWN_PATH = "src/werkzeug/local.py"
EXPECTED_TOOLS = {"get_source_span", "git_blame_why", "verify_claim", "list_symbols"}


@pytest.fixture
def bag() -> dict:
    return {}


@given("the MCP tools")
def _given_tools():
    """The tool functions are module-level; the When steps call them directly."""


@given("the running FastMCP server in-process")
def _given_server():
    """The FastMCP `app` is imported; the Then steps drive it via anyio."""


@when(parsers.parse('I call get_source_span for "{symbol}" in "{path}"'))
def _call_gss(bag, symbol, path):
    bag["span"] = tools.get_source_span(path, symbol)


@then(parsers.parse('it returns a grounded citation "{citation}"'))
def _check_grounded(bag, citation):
    assert bag["span"]["grounded"] is True
    assert bag["span"]["citation"] == citation


@then("calling get_source_span for a symbol with no static source refuses without a citation")
def _check_refuse(bag):
    refused = tools.get_source_span(KNOWN_PATH, "_generated_url_builder")
    assert refused["grounded"] is False and refused["citation"] is None
    assert "refusing rather than fabricating" in refused["refused_reason"]


@when("I verify a fabricated token and a grounded token")
def _verify_both(bag):
    bag["fab"] = tools.verify_claim(KNOWN_PATH, "release_local", ["Redis"])
    bag["ground"] = tools.verify_claim(KNOWN_PATH, "release_local", ["Local", "LocalStack"])


@then("the fabricated claim is REJECTED and the grounded claim is ACCEPTED")
def _check_verify(bag):
    assert bag["fab"]["decision"] == "REJECT"
    assert bag["ground"]["decision"] == "ACCEPT"
    assert bag["ground"]["citation"] == "src/werkzeug/local.py:23-32"


@when(parsers.parse('I ask git_blame_why for "{path}"'))
def _blame(bag, path):
    bag["why"] = tools.git_blame_why(path)


@then(parsers.parse("it reports the deciding thread {ref:d}"))
def _check_blame(bag, ref):
    assert bag["why"]["decided"] is True
    assert bag["why"]["ref"] == ref


@then(parsers.parse("it registers the tools {a}, {b}, {c} and {d}"))
def _check_registered(a, b, c, d):
    names = {t.name for t in anyio.run(app.list_tools)}
    assert names == EXPECTED_TOOLS, names
    assert {a, b, c, d} == EXPECTED_TOOLS


@then("a round-trip call to get_source_span over the MCP machinery returns a grounded citation")
def _roundtrip():
    async def _call():
        return await app.call_tool("get_source_span",
                                   {"path": KNOWN_PATH, "symbol": "release_local"})
    blocks = anyio.run(_call)
    data = json.loads(blocks[0].text)
    assert data["grounded"] is True
    assert data["citation"] == "src/werkzeug/local.py:23-32"

    # The refuse path must also survive the MCP serialization layer (null citation intact).
    async def _call_unknown():
        return await app.call_tool("get_source_span",
                                   {"path": KNOWN_PATH, "symbol": "_generated_url_builder"})
    refused = json.loads(anyio.run(_call_unknown)[0].text)
    assert refused["grounded"] is False and refused["citation"] is None
