"""Tests for GET /api/atlas — the facts-only big-picture view.

Every denominator must match overview()'s (the map's trusted fixtures), the per-package modules must
sum to the whole, and the import-graph dependency rollup must surface `core` as the top target.

The Atlas is FACTS-ONLY by design (teal, deterministic, no LLM): there is deliberately no AI summary
here — a static "AI" blurb that's always identical added no value and blurred the proven/inferred
line. The AI reasoning lives in the per-module /api/explain, where it's generated against a real node.
"""
from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from api.main import create_app  # noqa: E402


def _client(tmp_path) -> TestClient:
    return TestClient(create_app(gap_store=tmp_path / "g.json"))


def test_atlas_returns_200_with_facts_only(tmp_path):
    r = _client(tmp_path).get("/api/atlas")
    assert r.status_code == 200
    body = r.json()
    assert "facts" in body
    # Facts-only by design: there is NO AI summary in the atlas (it would always be identical).
    assert "synthesis" not in body, "the atlas must not serve an AI summary"


def test_atlas_denominators_equal_overview(tmp_path):
    c = _client(tmp_path)
    f = c.get("/api/atlas").json()["facts"]
    o = c.get("/api/overview").json()
    # The atlas REUSES overview's formulas exactly — they must agree number-for-number.
    assert f["modules_total"] == o["modules_total"] == 52
    assert f["modules_proven"] == o["modules_proven"] == 9
    assert f["decisions_recovered"] == o["decisions_recovered"] == 8
    assert f["high_risk_modules"] == o["high_risk_modules"] == 22
    assert f["gaps"] == o["gaps"]
    # Structural rollups specific to the atlas.
    assert f["packages"] == 7
    assert f["import_edges"] == 190


def test_per_package_modules_and_proven_sum_to_the_whole(tmp_path):
    f = _client(tmp_path).get("/api/atlas").json()["facts"]
    assert len(f["per_package"]) == f["packages"] == 7
    assert sum(p["modules"] for p in f["per_package"]) == f["modules_total"] == 52
    assert sum(p["proven"] for p in f["per_package"]) == f["modules_proven"] == 9
    assert sum(p["high_risk"] for p in f["per_package"]) == f["high_risk_modules"] == 22
    for p in f["per_package"]:  # every package row is fully populated
        assert p["package"] and p["modules"] >= 1 and p["kind_dominant"]


def test_dependencies_surface_core_as_the_top_target(tmp_path):
    f = _client(tmp_path).get("/api/atlas").json()["facts"]
    deps = f["dependencies"]
    assert deps, "expected cross-package import edges"
    # No self-loops; sorted descending by count.
    assert all(d["from_pkg"] != d["to_pkg"] for d in deps)
    counts = [d["count"] for d in deps]
    assert counts == sorted(counts, reverse=True)
    # `core` is the load-bearing center: both the explicit fact and the inbound rollup agree.
    assert f["top_dependency_target"] == "core"
    inbound: dict[str, int] = {}
    for d in deps:
        inbound[d["to_pkg"]] = inbound.get(d["to_pkg"], 0) + d["count"]
    assert max(inbound, key=lambda k: inbound[k]) == "core"


def test_proven_decisions_cite_a_pr_and_title_per_module(tmp_path):
    f = _client(tmp_path).get("/api/atlas").json()["facts"]
    pd = f["proven_decisions"]
    assert len(pd) == f["modules_proven"] == 9
    for d in pd:
        assert d["path"].startswith("src/werkzeug/")
        assert isinstance(d["pr"], int) and d["pr"] > 0
        assert d["title"], "every proven decision carries its golden-thread title"
    # 9 entries over 8 distinct PRs (one PR decides two modules) — the recovered-decisions count.
    assert len({d["pr"] for d in pd}) == f["decisions_recovered"] == 8
