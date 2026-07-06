"""Executable spec for the citation/grounding engine (binds specs/grounding.feature). Network-free."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.index import WerkzeugIndex  # noqa: E402

scenarios("../specs/grounding.feature")

KNOWN_PATH = "src/werkzeug/local.py"
KNOWN_SYMBOL = "release_local"
GROUNDED_EVIDENCE = ["Local", "LocalStack"]   # really referenced in release_local's span
FABRICATED_EVIDENCE = ["Redis"]               # appears nowhere in real code
UNKNOWN_SYMBOL = "_generated_url_builder"     # no static definition -> REFUSE


@pytest.fixture
def idx() -> WerkzeugIndex:
    return WerkzeugIndex.load()


@pytest.fixture
def bag() -> dict:
    return {}


@given("the Werkzeug source index")
def _given_index():
    """Bound to the `idx` fixture supplied to the When/Then steps."""


@when(parsers.parse('I look up the symbol "{symbol}" in "{path}"'))
def _lookup(bag, idx, symbol, path):
    bag["cite"] = idx.get_source_span(path, symbol)
    bag["symbol"] = symbol


@then("I get a citation whose start line really defines that symbol")
def _check_cite(bag):
    cite = bag["cite"]
    assert cite is not None
    first = cite.source.splitlines()[0].lstrip()
    assert first.startswith(("def ", "async def ", "class ")) and bag["symbol"] in first
    # Pin the real AST-resolved range at the pinned SHA so a fixture/gate regression is caught.
    assert (cite.start, cite.end) == (23, 32)
    assert cite.ref == "src/werkzeug/local.py:23-32"


@when("I verify a claim citing a token that no code in the span uses")
def _verify_fab(bag, idx):
    bag["verdict"] = idx.verify_claim(KNOWN_PATH, KNOWN_SYMBOL, FABRICATED_EVIDENCE)


@then("the gate REJECTS it")
def _check_reject(bag):
    assert bag["verdict"].decision == "REJECT"


@when("I verify a claim whose evidence really appears in the cited span")
def _verify_ground(bag, idx):
    bag["verdict"] = idx.verify_claim(KNOWN_PATH, KNOWN_SYMBOL, GROUNDED_EVIDENCE)


@then("the gate ACCEPTS it and returns the citation")
def _check_accept(bag):
    assert bag["verdict"].decision == "ACCEPT"
    assert bag["verdict"].citation and bag["verdict"].citation.startswith(KNOWN_PATH)


@when(parsers.parse('I ask why "{path}" is built this way'))
def _blame(bag, idx, path):
    bag["thread"] = idx.git_blame_why(path)


@then(parsers.parse("it returns the deciding thread {ref:d}"))
def _check_blame(bag, ref):
    assert bag["thread"] is not None
    assert bag["thread"]["ref"] == ref
    assert bag["thread"]["is_decision"] is True


@when("I look up a symbol that has no static definition")
def _lookup_unknown(bag, idx):
    bag["cite"] = idx.get_source_span(KNOWN_PATH, UNKNOWN_SYMBOL)


@then("it REFUSES with no citation")
def _check_refuse(bag):
    assert bag["cite"] is None
