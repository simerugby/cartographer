"""Executable spec for the eval gate (binds specs/eval.feature). Offline; computes the metrics once."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from pytest_bdd import given, scenarios, then

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval.run_eval import evaluate, gate_passes  # noqa: E402

scenarios("../specs/eval.feature")


@pytest.fixture(scope="module")
def metrics() -> dict:
    return evaluate()


@given("the eval metrics")
def _given_metrics():
    """Bound to the `metrics` fixture supplied to the Then steps."""


@then("no fabrication case is accepted")
def _zero_fab(metrics):
    assert metrics["fabrications_accepted"] == 0
    assert metrics["fabrications_total"] >= 5  # a meaningful denominator


@then("there are zero refusal failures across all k runs")
def _passk(metrics):
    assert metrics["refusal_passk_failures"] == 0
    assert metrics["refusal_k"] >= 5


@then("every grounded case is cited")
def _coverage(metrics):
    ok, total = metrics["answer_coverage"]
    assert ok == total and total >= 5


@then("gap precision and recall are both 1.0")
def _gap(metrics):
    assert metrics["gap_precision"] == 1.0 and metrics["gap_recall"] == 1.0
    assert metrics["true_gaps"] >= 1


@then("every pipeline case is correct")
def _pipeline(metrics):
    assert not metrics["pipeline_failures"]
    assert metrics["pipeline_total"] >= 2


@then("the gate passes")
def _gate(metrics):
    assert gate_passes(metrics)
