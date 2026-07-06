#!/usr/bin/env python3
"""Verify the candidate question set against the deterministic gate, then bake the verified ones.

Each grounded candidate must ACCEPT (its evidence tokens really appear in the cited symbol's span);
each refuse candidate must REJECT. Verified questions are baked into agent/llm_cache.json (so they
answer instantly on the cached/hybrid path) and recorded in agent/fixtures/golden_questions.json
(the suggested-chip + demo pool). Honesty is enforced by the gate — unverified candidates are dropped.

Usage:  cartographer/.venv/Scripts/python.exe cartographer/scripts/seed_questions.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT))
from agent import config  # noqa: E402
from agent.index import WerkzeugIndex  # noqa: E402
from agent.llm import cache_key, default_cache_path  # noqa: E402
from agent.pipeline import classify_prompt, draft_prompt, retrieve  # noqa: E402

CANDIDATES = _ROOT / "eval" / "question_candidates.json"
GOLDEN = _ROOT / "agent" / "fixtures" / "golden_questions.json"


def main() -> int:
    index = WerkzeugIndex.load()
    cands = json.loads(CANDIDATES.read_text(encoding="utf-8"))["candidates"]
    cache = json.loads(default_cache_path().read_text(encoding="utf-8")) if default_cache_path().exists() else {}

    kept, dropped = [], []
    for c in cands:
        v = index.verify_claim(c["path"], c["symbol"], c["evidence"])
        want_accept = c["type"] == "grounded"
        ok = (v.decision == "ACCEPT") if want_accept else (v.decision == "REJECT")
        if not ok:
            dropped.append((c["type"], c["symbol"], c["evidence"], v.decision))
            continue
        q = c["question"]
        cache[cache_key(config.MODEL_LITE, classify_prompt(q))] = json.dumps({"category": "why-decision"})
        ctx = retrieve(q, index)
        draft = {"answer": c["answer"], "path": c["path"], "symbol": c["symbol"], "evidence": c["evidence"]}
        cache[cache_key(config.MODEL_PRO, draft_prompt(q, ctx))] = json.dumps(draft)
        kept.append({
            "question": q, "type": c["type"], "path": c["path"], "symbol": c["symbol"],
            "evidence": c["evidence"], "thread_ref": c["thread_ref"],
            "expected_route": "answer" if want_accept else "gap",
            "citation": v.citation if want_accept else None,
        })

    default_cache_path().write_text(json.dumps(cache, indent=2) + "\n", encoding="utf-8")
    GOLDEN.write_text(json.dumps({"questions": kept}, indent=2) + "\n", encoding="utf-8")

    g = sum(k["type"] == "grounded" for k in kept)
    r = sum(k["type"] == "refuse" for k in kept)
    print(f"VERIFIED + baked: {len(kept)}/{len(cands)}  (grounded {g}, refuse {r}); cache now {len(cache)} entries")
    if dropped:
        print(f"DROPPED {len(dropped)} (gate disagreed):")
        for t, s, e, d in dropped:
            print(f"  [{t}] {s} {e} -> {d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
