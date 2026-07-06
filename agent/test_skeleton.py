"""Phase 2 guard: the display-only map skeleton is complete + consistent with the source index.

The skeleton (agent/fixtures/werkzeug_skeleton.json) drives the 52-node community map. It must mirror
the source index exactly, carry a baked position for every module (deterministic recordings), and
reference only real modules in its import graph. It is display-only — never a citation source.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.index import WerkzeugIndex  # noqa: E402

_SKEL = json.loads((Path(__file__).resolve().parent / "fixtures" / "werkzeug_skeleton.json").read_text(
    encoding="utf-8"))
_EXPECTED_PACKAGES = {"core", "routing", "sansio", "datastructures", "wrappers", "debug", "middleware"}


def test_skeleton_mirrors_the_source_index():
    assert set(_SKEL["modules"]) == set(WerkzeugIndex.load().modules()), "skeleton must mirror the index"
    assert len(_SKEL["modules"]) == 52


def test_every_module_has_a_baked_position():
    assert set(_SKEL["positions"]) == set(_SKEL["modules"]), "every module needs a baked position"
    for p in _SKEL["positions"].values():
        assert isinstance(p["x"], (int, float)) and isinstance(p["y"], (int, float))


def test_import_edges_reference_real_modules():
    mods = set(_SKEL["modules"])
    assert _SKEL["import_edges"], "expected intra-werkzeug import edges"
    for s, t in _SKEL["import_edges"]:
        assert s in mods and t in mods and s != t


def test_packages_and_kinds_are_well_formed():
    assert set(_SKEL["packages"]) == _EXPECTED_PACKAGES
    for m in _SKEL["modules"].values():
        assert m["package"] in _EXPECTED_PACKAGES
        assert m["kind"] in ("class", "function", "mixed", "module")
        assert m["symbols"] >= 0 and m["loc"] >= 1
