"""Citation/grounding engine over the pinned Werkzeug fixture.

Wraps the proven AST gate (`grounding/gate.py` — the 13/13 source-of-truth for spans) into a
multi-file index over the captured Werkzeug sources, plus `get_source_span`, the deterministic
`verify_claim`, and `git_blame_why`. Anything it cannot resolve from real STATIC source REFUSES
(no citation) — it never fabricates a line, which covers runtime-generated code such as the
routing bytecode URL builder.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import NamedTuple

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "grounding"))
import gate  # noqa: E402  — grounding/gate.py, the 13/13 citation gate

_FIX = _ROOT / "agent" / "fixtures"


class Citation(NamedTuple):
    path: str
    start: int
    end: int
    source: str

    @property
    def ref(self) -> str:
        return f"{self.path}:{self.start}-{self.end}"


# Curated provenance map: cited module -> deciding golden-thread ref. Grounded in the golden set
# (the PR/issue that decided each module; see WERKZEUG-RESULT.md + fixtures/golden_threads.json).
# The first block is the GATE B seed; the second is the Phase-9 thread expansion (scripts/
# ingest_threads.py — each thread proven is_decision and mapped to a single indexed module by the
# deciding PR's primary changed file). Routing in pipeline._SEED_ROUTE_MODULES is NOT derived from
# this dict and stays the original 5 — extending this only grows the grounded provenance set.
MODULE_DECISIONS: dict[str, int] = {
    "src/werkzeug/local.py": 1778,
    "src/werkzeug/formparser.py": 2017,
    "src/werkzeug/sansio/multipart.py": 2017,
    "src/werkzeug/routing/rules.py": 1281,
    "src/werkzeug/routing/map.py": 3005,
    # Phase 9 — non-core modules moved from amber `partial` to grounded `answer`.
    "src/werkzeug/datastructures/structures.py": 2968,
    "src/werkzeug/wrappers/request.py": 2964,
    "src/werkzeug/serving.py": 2926,
    "src/werkzeug/urls.py": 2828,
}


class WerkzeugIndex:
    """The source of truth for citations over the pinned Werkzeug fixture."""

    def __init__(self, sources: dict[str, str], threads: list[dict]):
        self._sources = sources
        self._threads = {t["ref"]: t for t in threads}
        # per-file symbol index in the gate's format: {path: {symbol: (start, end, span)}}
        self._index = {p: gate.index_symbols(src) for p, src in sources.items()}

    @classmethod
    def load(cls) -> WerkzeugIndex:
        src = json.loads((_FIX / "werkzeug_sources.json").read_text(encoding="utf-8"))["files"]
        thr = json.loads((_FIX / "golden_threads.json").read_text(encoding="utf-8"))["threads"]
        return cls(src, thr)

    def modules(self) -> list[str]:
        return sorted(self._sources)

    def source(self, path: str) -> str | None:
        return self._sources.get(path)

    def symbols(self, path: str) -> list[str]:
        return sorted(self._index.get(path, {}))

    def get_source_span(self, path: str, symbol: str) -> Citation | None:
        """Citation for a symbol, or None (REFUSE) if it has no static source span. A name may have
        several definitions (the gate keeps all); for a context-free citation pick the most complete
        one (widest span). A single definition is returned unchanged."""
        file_index = self._index.get(path)
        if not file_index or symbol not in file_index:
            return None
        s, e, span = max(file_index[symbol], key=lambda c: c[1] - c[0])  # the most complete definition
        return Citation(path, s, e, span)

    def verify_claim(self, path: str, symbol: str, evidence: list[str]) -> gate.Verdict:
        """Deterministic grounding gate over the cited span (the 13/13 gate, on real Werkzeug)."""
        return gate.verify(self._index.get(path, {}), path, symbol, evidence)

    def git_blame_why(self, path: str) -> dict | None:
        """The deciding PR/issue thread for a module, or None if no recorded design decision."""
        ref = MODULE_DECISIONS.get(path)
        if ref is None:
            return None
        thread = self._threads.get(ref)
        return thread if thread and thread.get("is_decision") else None
