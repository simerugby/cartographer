"""Knowledge-capture loop: a recovered rationale attaches to a logged gap and persists across sessions."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.gaps import GapRecord  # noqa: E402
from agent.memory import GapMemory  # noqa: E402


def _gap(q: str = "why is serving structured exactly like this?") -> GapRecord:
    return GapRecord(question=q, why_unrecoverable="no rationale recorded",
                     module="src/werkzeug/serving.py", sole_keeper="keeper-abc123",
                     concentration=0.8, last_touched="2024-01-01", risk=3)


def test_capture_round_trip_persists_across_sessions(tmp_path):
    store = tmp_path / "g.json"
    m = GapMemory(store)
    g = _gap()
    m.record(g)
    rec = m.capture(g.question, "We kept the dev server thin on purpose.", name="Ana", identity="hash1234abcd")
    assert rec is not None
    assert rec.recovered is True
    assert rec.captured_answer == "We kept the dev server thin on purpose."
    # captured_by is the VERIFIED identity hash; the self-reported name is separate.
    assert rec.captured_by == "hash1234abcd" and rec.captured_name == "Ana" and rec.captured_at
    # A fresh session (new GapMemory over the same file) sees the recovered gap.
    again = GapMemory(store).gaps()
    row = next(r for r in again if r.question == g.question)
    assert row.recovered is True and row.captured_answer == "We kept the dev server thin on purpose."
    assert row.captured_by == "hash1234abcd" and row.captured_name == "Ana"


def test_capture_unknown_question_returns_none(tmp_path):
    m = GapMemory(tmp_path / "g.json")
    assert m.capture("never recorded", "an answer") is None


def test_old_gap_rows_without_capture_fields_still_load(tmp_path):
    """Backward-compat: a gaps.json row written before the capture fields existed loads with defaults."""
    store = tmp_path / "g.json"
    store.write_text(
        '{"why is serving structured exactly like this?": {'
        '"question": "why is serving structured exactly like this?", '
        '"why_unrecoverable": "no rationale", "module": "src/werkzeug/serving.py", '
        '"sole_keeper": "keeper-abc123", "concentration": 0.8, "last_touched": "2024-01-01", '
        '"risk": 3, "kind": "refused"}}',
        encoding="utf-8")
    rows = GapMemory(store).gaps()
    assert rows and rows[0].recovered is False and rows[0].captured_answer is None
