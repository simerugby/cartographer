"""Executable spec for the FastAPI serving layer (binds specs/serving.feature). Offline TestClient."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.index import MODULE_DECISIONS  # noqa: E402
from api.main import create_app  # noqa: E402

scenarios("../specs/serving.feature")


@pytest.fixture
def client(tmp_path) -> TestClient:
    return TestClient(create_app(gap_store=tmp_path / "gaps.json"))


@pytest.fixture
def bag() -> dict:
    return {}


@given("the Cartographer API")
def _given_api():
    """The `client` fixture provides a fresh app (isolated temp gap store) to each scenario."""


@when("I GET /api/health")
def _get_health(client, bag):
    bag["r"] = client.get("/api/health").json()


@then("it returns ok")
def _ok(bag):
    assert bag["r"]["status"] == "ok" and bag["r"]["modules"] >= 5


@when(parsers.parse('I ask "{q}"'))
def _ask(client, bag, q):
    bag["r"] = client.get("/api/ask", params={"q": q}).json()


@then(parsers.parse('the response is an answer citing "{cit}" with thread {ref:d}'))
def _answer(bag, cit, ref):
    r = bag["r"]
    assert r["route"] == "answer" and r["citation"] == cit and r["thread_ref"] == ref


@then("the response is a gap with a REJECT verdict")
def _gap(bag):
    assert bag["r"]["route"] == "gap" and bag["r"]["verdict"] == "REJECT"


@then("the gap then appears in /api/gaps with a pseudonymized owner")
def _gaps(client, bag):
    gaps = client.get("/api/gaps").json()["gaps"]
    assert gaps and gaps[0]["sole_keeper"].startswith("keeper-")


@then(parsers.parse("the response is an error (no crash, no live LLM, and no bus-factor gap is logged)"))
def _error_no_gap(client, bag):
    # An off-cache/transient miss never reached the gate -> it's an ERROR, NOT a fabricated bus-factor
    # gap. Graceful (HTTP 200, no live call on the cached path) and the ASKED question is never logged as
    # a gap (the seeded demo gaps are unrelated and may be present).
    assert bag["r"]["route"] == "error" and bag["r"]["verdict"] == "ERROR"
    asked = bag["r"]["question"]
    gaps = client.get("/api/gaps").json()["gaps"]
    assert not any(g["question"] == asked for g in gaps), "an error must not fabricate a gap for the asked question"


@when("I GET /api/graph")
def _get_graph(client, bag):
    bag["r"] = client.get("/api/graph").json()


@then("it returns nodes for the cited modules each with a deciding thread and a risk rating")
def _graph(bag):
    g = bag["r"]
    leaves = [n for n in g["nodes"] if not n["data"].get("isParent")]
    parents = [n for n in g["nodes"] if n["data"].get("isParent")]
    assert len(leaves) >= 52, f"expected the full module map, got {len(leaves)} leaves"
    assert len(parents) >= 7, "expected the 7 package community parent nodes"
    grounded = [n for n in leaves if n["data"]["thread"] is not None]
    inferred = [n for n in leaves if n["data"]["thread"] is None]
    # the full repo is drawn (52 modules) clustered by package; cited core grounded, rest inferred.
    assert len(grounded) >= 5 and inferred, "need a grounded cited core + inferred modules"
    grounded_paths = {n["data"]["id"] for n in grounded}
    assert set(MODULE_DECISIONS) <= grounded_paths, "every decision module must be grounded (no swap)"
    for n in grounded:
        assert n["data"]["risk"] >= 1 and n["data"]["provenance"] == "grounded"
    for n in leaves:
        d = n["data"]
        assert "label" in d and d["provenance"] in ("grounded", "inferred")
        assert d.get("package") and d.get("parent") == f"pkg:{d['package']}"
        assert "position" in n, "leaf nodes carry a baked deterministic position"
    provs = {e["data"]["prov"] for e in g["edges"]}
    assert "extracted" in provs and provs <= {"extracted", "inferred"}


@when(parsers.parse('I GET /api/source for "{path}"'))
def _get_source(client, bag, path):
    bag["r"] = client.get("/api/source", params={"path": path}).json()


@then("it returns the real module source text")
def _source(bag):
    src = bag["r"]["source"]
    assert "def " in src or "class " in src


# --- Phase 5: live-path denial-of-wallet guards ---

class _LiveishProvider:
    """Simulates a live provider: canned classify/draft + a _used counter (each generate = a 'live call')."""

    def __init__(self):
        self._used = 0

    def generate(self, model: str, prompt: str) -> str:
        import json as _json

        from agent.config import MODEL_LITE
        self._used += 1
        return _json.dumps({"category": "why-decision"} if model == MODEL_LITE else
                           {"answer": "x", "path": "src/werkzeug/local.py", "symbol": "Local",
                            "evidence": ["ContextVar"]})


def test_overlong_question_rejected_without_a_provider_call(tmp_path):
    client = TestClient(create_app(gap_store=tmp_path / "g.json"))
    r = client.get("/api/ask", params={"q": "x" * 5000}).json()
    assert r["route"] == "gap" and "too long" in r["reason"]


def test_live_rate_limit_returns_429_after_quota(tmp_path, monkeypatch):
    from api import main as main_mod
    monkeypatch.setattr(main_mod.config, "LLM_MODE", "hybrid")
    monkeypatch.setattr(main_mod.config, "LIVE_RATE_LIMIT", 3)
    client = TestClient(create_app(gap_store=tmp_path / "g.json", provider=_LiveishProvider()))
    q = {"q": "why does Local use ContextVar?"}
    for _ in range(3):
        assert client.get("/api/ask", params=q).status_code == 200  # each makes a live call -> counted
    assert client.get("/api/ask", params=q).status_code == 429       # quota exhausted for this identity


def test_overview_tiles(tmp_path):
    o = TestClient(create_app(gap_store=tmp_path / "g.json")).get("/api/overview").json()
    # Honest denominator: 9 proven modules (5 GATE B seeds + 4 Phase-9 deciding threads). A hardcoded
    # count (not len(MODULE_DECISIONS)) so an API regression returning the wrong number is caught.
    assert o["modules_total"] >= 52 and o["modules_proven"] == 9
    assert o["decisions_recovered"] >= 1 and o["fabrications"] == 0


class _RejectingProvider:
    """Canned classify (why-decision) + an UNGROUNDED draft (empty evidence) so the deterministic gate
    REJECTs -> a real bus-factor gap. (A cache miss is now an ERROR, not a gap, so a gap test must drive
    a genuine gate rejection, not rely on the off-cache path.)"""

    def __init__(self):
        self._used = 0

    def generate(self, model: str, prompt: str) -> str:
        import json as _json

        from agent.config import MODEL_LITE
        self._used += 1
        if model == MODEL_LITE:
            return _json.dumps({"category": "why-decision"})
        return _json.dumps({"answer": "unprovable", "path": "src/werkzeug/serving.py",
                            "symbol": "run_simple", "evidence": []})  # empty evidence -> gate REJECT


def test_module_hint_anchors_a_click_to_ask_so_the_gap_logs(tmp_path):
    """The click-to-ask fix: &module=<path> anchors a refusal to THAT module so it carries the module's
    blame and a bus-factor gap is logged (the bug: a composed question lost the module -> no gap). Driven
    through a REAL gate REJECT (why-decision + ungrounded claim), not the off-cache path (now an error)."""
    client = TestClient(create_app(gap_store=tmp_path / "g.json", provider=_RejectingProvider()))
    r = client.get("/api/ask", params={"q": "why is serving structured exactly like this",
                                        "module": "src/werkzeug/serving.py"}).json()
    assert r["route"] == "gap" and r["module"] == "src/werkzeug/serving.py"  # the hint anchored it
    assert any(g["module"] == "src/werkzeug/serving.py"
               for g in client.get("/api/gaps").json()["gaps"])  # and the gap row appears


class _RaisingProvider:
    """Every call fails like a live auth/quota error (the RefreshError the user hit on local hybrid)."""

    def __init__(self):
        self._used = 0

    def generate(self, model: str, prompt: str) -> str:
        from agent.llm import LiveError
        raise LiveError("Reauthentication is needed")


def test_ask_provider_error_is_an_error_not_a_gap(tmp_path):
    """A transient live failure must surface as route='error' (retry/reauth), NEVER be logged as a gap."""
    client = TestClient(create_app(gap_store=tmp_path / "g.json", provider=_RaisingProvider()))
    r = client.get("/api/ask", params={"q": "why does Local use ContextVar?"}).json()
    assert r["route"] == "error" and r["verdict"] == "ERROR"
    assert "gcloud auth application-default login" in r["reason"]
    assert client.get("/api/gaps").json()["gaps"] == []  # nothing persisted


def test_capture_endpoint_records_a_recovered_answer(tmp_path):
    """The knowledge-capture loop: log a gap (real gate REJECT), then POST /api/capture -> recovered."""
    client = TestClient(create_app(gap_store=tmp_path / "g.json", provider=_RejectingProvider()))
    q = "why is serving structured exactly like this"
    client.get("/api/ask", params={"q": q, "module": "src/werkzeug/serving.py"})  # logs the gap
    r = client.post("/api/capture", json={"question": q, "answer": "We kept it thin on purpose.", "by": "Ana"})
    assert r.status_code == 200
    rec = r.json()["gap"]
    assert rec["recovered"] is True and rec["captured_answer"] == "We kept it thin on purpose."
    # The self-reported name is kept separate; captured_by is the VERIFIED hash, never the forgeable name.
    assert rec["captured_name"] == "Ana"
    assert rec["captured_by"] and rec["captured_by"] != "Ana"
    assert rec["captured_at"]
    row = next(g for g in client.get("/api/gaps").json()["gaps"] if g["question"] == q)
    assert row["recovered"] is True and row["captured_answer"] == "We kept it thin on purpose."


def test_capture_unknown_question_is_404(tmp_path):
    client = TestClient(create_app(gap_store=tmp_path / "g.json"))
    r = client.post("/api/capture", json={"question": "never asked", "answer": "x"})
    assert r.status_code == 404


def test_ask_grounded_answer_carries_the_advisory_judge(tmp_path):
    """A gate-ACCEPTED answer carries the advisory LLM-judge second opinion (cached/seeded), additively —
    the verdict (route/citation) is the deterministic gate's; the judge only annotates."""
    client = TestClient(create_app(gap_store=tmp_path / "g.json"))
    r = client.get("/api/ask", params={
        "q": "Why does werkzeug.local use ContextVars instead of thread-local storage?"}).json()
    assert r["route"] == "answer" and r["citation"]
    assert "judge" in r and isinstance(r["judge"]["agrees"], bool) and "note" in r["judge"]


def test_demo_gap_store_auto_seeds_clean_rows(tmp_path):
    """A fresh instance auto-seeds a real bus-factor report from the cached refusals — never empty for a
    judge, and never polluted by a prior live-call's auth error or leaked source/docstring text."""
    client = TestClient(create_app(gap_store=tmp_path / "g.json"))
    gaps = client.get("/api/gaps").json()["gaps"]
    assert gaps, "the demo gap report must not be empty on a fresh instance"
    for g in gaps:
        reason = g["why_unrecoverable"]
        assert "RefreshError" not in reason and "gcloud" not in reason and "live Gemini" not in reason
        assert "\n" not in reason, "gap reasons must be single-line (no leaked source/docstring)"
        assert g["kind"] in ("refused", "undocumented")


def test_module_hint_path_traversal_is_ignored(tmp_path):
    client = TestClient(create_app(gap_store=tmp_path / "g.json"))
    r = client.get("/api/ask", params={"q": "why is this built this way", "module": "../../etc/passwd"})
    assert r.status_code == 200 and r.json()["module"] != "../../etc/passwd"  # bogus path ignored, no crash


def test_module_detail_core_noncore_and_404(tmp_path):
    client = TestClient(create_app(gap_store=tmp_path / "g.json"))
    core = client.get("/api/module/src/werkzeug/local.py").json()
    assert core["indexed"] is True and core["thread"] and core["symbols"]
    noncore = client.get("/api/module/src/werkzeug/datastructures/headers.py").json()
    assert noncore["indexed"] is False and noncore["thread"] is None and noncore["blame"]  # the gap point
    assert client.get("/api/module/src/werkzeug/does_not_exist.py").status_code == 404
