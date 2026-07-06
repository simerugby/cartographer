"""Executable spec for the gap report + compounding memory (binds specs/gap_report.feature). Offline."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from pytest_bdd import given, scenarios, then, when

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.gaps import GapRecord, build_gap, rank  # noqa: E402
from agent.index import WerkzeugIndex  # noqa: E402
from agent.llm import get_provider  # noqa: E402
from agent.memory import GapMemory  # noqa: E402
from agent.pipeline import Answer, answer_why  # noqa: E402

scenarios("../specs/gap_report.feature")

REFUSE_Q = "Why does werkzeug.local depend on Redis for storage?"
GROUNDED_Q = "Why does werkzeug.local use ContextVars instead of thread-local storage?"


@pytest.fixture
def bag(tmp_path) -> dict:
    return {"index": WerkzeugIndex.load(), "provider": get_provider(), "tmp": tmp_path}


@given("a refused \"why\" about werkzeug.local (cached)")
def _refused(bag):
    bag["answer"] = answer_why(REFUSE_Q, bag["index"], bag["provider"])


@given("a grounded \"why\" about werkzeug.local (cached)")
def _grounded(bag):
    bag["answer"] = answer_why(GROUNDED_Q, bag["index"], bag["provider"])


@given("a refused \"why\" with no module ownership data")
def _no_owner(bag):
    bag["answer"] = Answer("gap", "why was X chosen?", "", None, None, None,
                           "REJECT", "classified unanswerable", "unanswerable", module=None)


@given("gap rows for several modules")
def _several(bag):
    bag["gaps"] = [
        GapRecord("q1", "r", "src/werkzeug/sansio/multipart.py", "keeper-b84448", 0.50, "d", 2),
        GapRecord("q2", "r", "src/werkzeug/routing/map.py", "keeper-6d4085", 0.82, "d", 3),
        GapRecord("q3", "r", "src/werkzeug/local.py", "keeper-6d4085", 0.68, "d", 2),
    ]


@given("a gap recorded in a first session store")
def _session1(bag):
    a = answer_why(REFUSE_Q, bag["index"], bag["provider"])
    g = build_gap(a)
    store = bag["tmp"] / "gaps.json"
    m1 = GapMemory(store)
    assert m1.record(g) is True       # newly added in session 1
    bag["store"] = store
    bag["gap"] = g


@when("I build the gap row")
def _build(bag):
    bag["row"] = build_gap(bag["answer"])


@when("I rank them")
def _rank(bag):
    bag["ranked"] = rank(bag["gaps"])


@when("a second session opens the same store")
def _session2(bag):
    bag["m2"] = GapMemory(bag["store"])  # fresh instance == new session, same file


@then("it records the verifier's reason, a pseudonymized sole-keeper, and a 1-3 risk rating")
def _check_gap(bag):
    row = bag["row"]
    assert row is not None
    assert "Redis" in row.why_unrecoverable
    assert row.sole_keeper.startswith("keeper-")        # pseudonymized, never a real login
    assert row.module == "src/werkzeug/local.py"
    assert 1 <= row.risk <= 3


@then("there is no gap row")
def _no_gap(bag):
    assert bag["row"] is None


@then("the highest-concentration module comes first")
def _ranked_first(bag):
    assert bag["ranked"][0].module == "src/werkzeug/routing/map.py"
    assert bag["ranked"][0].concentration == 0.82


@then("the gap is already known and appears in the report")
def _known(bag):
    m2 = bag["m2"]
    assert m2.is_known(REFUSE_Q) is True
    assert m2.record(bag["gap"]) is False               # not newly added (compounding)
    assert any(g.question == REFUSE_Q for g in m2.gaps())
