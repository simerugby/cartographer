"""Phase 1 guard: the source index spans ALL 52 Werkzeug modules.

Growing werkzeug_sources.json from 5 to 52 modules is what makes a live answer about ANY module
groundable to a real file:line (the basis of the upcoming amber 'partial' route). This asserts the
scale held and that a non-decision module is now source-indexed yet still has no deciding thread
(exactly the bus-factor / partial signal).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.index import MODULE_DECISIONS, WerkzeugIndex  # noqa: E402

_NON_CORE = "src/werkzeug/datastructures/headers.py"  # not a decision module


def test_index_spans_all_52_modules():
    # 52 is the .py module count of src/werkzeug at the pinned SHA (tag 3.1.8). If PINNED_SHA in
    # scripts/build_werkzeug_fixtures.py is bumped and the count changes, update this literal.
    mods = WerkzeugIndex.load().modules()
    assert len(mods) == 52, f"expected 52 modules, got {len(mods)}"
    assert all(m.startswith("src/werkzeug/") and m.endswith(".py") for m in mods)


def test_non_core_module_is_source_indexed_but_threadless():
    ix = WerkzeugIndex.load()
    assert _NON_CORE not in MODULE_DECISIONS, "fixture assumption: this module has no deciding thread"
    assert ix.source(_NON_CORE) is not None, "non-core module must now have indexed source"
    assert ix.symbols(_NON_CORE), "non-core module must have indexed AST symbols (groundable)"
    assert ix.git_blame_why(_NON_CORE) is None, "non-core module must have no deciding thread (the gap)"
