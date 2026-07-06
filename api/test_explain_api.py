"""Tests for GET /api/explain — the AI EXPLAINER endpoint (the amber side of the firewall).

The endpoint returns the amber envelope (teal basis + amber synthesis), NEVER a verdict. It reuses
the /api/ask denial-of-wallet guards (length cap, path-traversal safety) and degrades to
available=false / 200 on a cache miss (never 500) so the teal basis always renders on the cached
deploy. Synthesis prose carries NO citation-shaped token.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.config import MAX_QUESTION_CHARS  # noqa: E402
from api.main import create_app  # noqa: E402

_CITATION_TOKEN = re.compile(r"\b\w+\.py\b|:\d+-\d+|#\d+|src/werkzeug")
_FORBIDDEN_KEYS = ("verdict", "route", "citation", "thread_url", "reason", "evidence", "checked")


def _client(tmp_path) -> TestClient:
    return TestClient(create_app(gap_store=tmp_path / "g.json"))


def test_explain_module_baked_returns_amber_envelope(tmp_path):
    r = _client(tmp_path).get("/api/explain", params={"path": "src/werkzeug/local.py"})
    assert r.status_code == 200
    env = r.json()
    assert env["kind"] == "inferred" and env["advisory"] is True
    for k in _FORBIDDEN_KEYS:
        assert k not in env, f"{k!r} leaked into the explain envelope"
    # Teal basis: the import-graph neighbor + the deciding PR ref live here (NOT in synthesis).
    assert env["basis"]["imports"] == ["src/werkzeug/wsgi.py"]
    assert env["basis"]["thread_ref"] == 1778
    # Amber synthesis (baked in cached mode) is prose-only and citation-free.
    s = env["synthesis"]
    assert s is not None and env["available"] is True
    assert s["confidence"] in ("low", "medium")
    for blob in [s["likely_answer"], s["reasoning"], *s["open_questions"]]:
        leak = _CITATION_TOKEN.search(blob)
        assert leak is None, f"synthesis leaked a citation token {leak.group()!r}: {blob!r}"
        assert "thread_ref" not in s and "citation" not in s


def test_explain_non_baked_degrades_to_basis_only(tmp_path):
    """A real module with no baked synthesis -> 200, synthesis=null, available=false, teal basis."""
    r = _client(tmp_path).get("/api/explain", params={"path": "src/werkzeug/http.py"})
    assert r.status_code == 200
    env = r.json()
    assert env["synthesis"] is None and env["available"] is False
    assert env["basis"]["imports"] or env["basis"]["imported_by"]  # the teal basis still renders


def test_explain_gap_mode_baked(tmp_path):
    r = _client(tmp_path).get("/api/explain", params={
        "path": "src/werkzeug/local.py", "for": "gap",
        "question": "Why does Local depend on Redis for cross-process context sharing?"})
    assert r.status_code == 200
    env = r.json()
    s = env["synthesis"]
    assert s is not None and "way_forward" in s and isinstance(s["way_forward"], list)
    assert "risk_plain" in s and "hypothesis" in s and isinstance(s["capture_questions"], list)
    for k in _FORBIDDEN_KEYS:
        assert k not in env
    # gap-mode prose (hypothesis + risk_plain + capture questions + every way_forward step) is also
    # citation-free.
    for blob in [s["hypothesis"], s["risk_plain"], *s["capture_questions"], *s["way_forward"]]:
        leak = _CITATION_TOKEN.search(blob)
        assert leak is None, f"way-forward leaked a citation token {leak.group()!r}: {blob!r}"


class _RaisingProvider:
    """generate() raises a live ProviderError — to prove the endpoint degrades to 200, never 500."""

    def generate(self, model: str, prompt: str) -> str:
        from agent.llm import LiveError
        raise LiveError("simulated live failure")


def test_explain_provider_error_degrades_to_200_not_500(tmp_path):
    client = TestClient(create_app(gap_store=tmp_path / "g.json", provider=_RaisingProvider()))
    r = client.get("/api/explain", params={"path": "src/werkzeug/local.py"})
    assert r.status_code == 200  # a live failure is NEVER a 500
    env = r.json()
    assert env["available"] is False and env["synthesis"] is None
    assert env["basis"]["thread_ref"] == 1778  # the teal basis still renders


def test_explain_unknown_path_is_404_not_500(tmp_path):
    r = _client(tmp_path).get("/api/explain", params={"path": "../../etc/passwd"})
    assert r.status_code == 404  # path-traversal safe: only a real module is honored


def test_explain_overlong_question_rejected_before_spend(tmp_path):
    r = _client(tmp_path).get("/api/explain", params={
        "path": "src/werkzeug/local.py", "for": "gap", "question": "x" * (MAX_QUESTION_CHARS + 1)})
    assert r.status_code == 400
