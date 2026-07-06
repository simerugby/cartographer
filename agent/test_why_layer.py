"""Executable spec for the git-"why" layer (binds specs/why_layer.feature via pytest-bdd).

Network-free: loads the committed fixtures and RE-DERIVES each verdict with agent.why, so the
test proves the deterministic screen rather than trusting the baked label.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from pytest_bdd import given, scenarios, then

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.why import assess_rationale  # noqa: E402

scenarios("../specs/why_layer.feature")

FIX = Path(__file__).resolve().parent / "fixtures"
PINNED_SHA = "c1a26b45fb06d5e086b4d6be820c3302f588d815"
CITED = [
    "src/werkzeug/local.py", "src/werkzeug/formparser.py", "src/werkzeug/sansio/multipart.py",
    "src/werkzeug/routing/rules.py", "src/werkzeug/routing/map.py",
]


@pytest.fixture
def threads() -> list[dict]:
    data = json.loads((FIX / "golden_threads.json").read_text(encoding="utf-8"))
    return data["threads"]


@pytest.fixture
def sources() -> dict:
    return json.loads((FIX / "werkzeug_sources.json").read_text(encoding="utf-8"))


@given("the captured Werkzeug golden threads")
def _threads_given():
    """Binds the Gherkin Given; the data is supplied to the Then steps by the `threads` fixture."""


@given("the captured Werkzeug sources")
def _sources_given():
    """Binds the Gherkin Given; the data is supplied to the Then steps by the `sources` fixture."""


@then("the decision threads each carry at least two rationale markers and are judged decisions")
def _decisions(threads):
    decisions = [t for t in threads if t["expected"] == "decision"]
    assert len(decisions) >= 4  # the 4 GATE B seeds + any Phase-9 expansion threads
    for t in decisions:
        v = assess_rationale(t["title"], t["thread_text"])
        assert v.is_decision, t["ref"]
        assert len(v.markers) >= 2, (t["ref"], v.markers)


@then("the chore PR is not a decision and is flagged a chore by its title")
def _chore(threads):
    chores = [t for t in threads if t["expected"] == "chore"]
    assert chores, "expected a chore negative case"
    for t in chores:
        v = assess_rationale(t["title"], t["thread_text"])
        assert not v.is_decision and v.chore_title, t["ref"]


@then("every thread's recomputed verdict matches its ground-truth label")
def _all_match(threads):
    for t in threads:
        v = assess_rationale(t["title"], t["thread_text"])
        expected_decision = t["expected"] == "decision"
        assert v.is_decision == expected_decision, (t["ref"], t["expected"], v)


@then("each cited module is present with non-empty source at the pinned SHA")
def _sources_present(sources):
    assert sources["pinned_sha"] == PINNED_SHA
    for path in CITED:
        assert sources["files"].get(path), f"missing source: {path}"
        assert "def " in sources["files"][path] or "class " in sources["files"][path]
