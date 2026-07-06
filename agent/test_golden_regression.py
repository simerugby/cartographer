"""Regression guard: the cached golden set stays byte-identical as the index grows 5 -> 52.

The cached demo path keys every answer on sha256(model, prompt); the draft prompt embeds the
module/symbols/thread that pipeline.retrieve() resolves. Growing the source index would change
retrieval for some questions (proven: the Map.update question flips when datastructures/headers.py
joins the index), moving their cache key and SILENTLY degrading the answer to a refusal on a miss.
retrieve() is therefore frozen to pipeline._SEED_ROUTE_MODULES. This test fails CLOSED the instant any
change moves a golden cache key — it asserts the classify key is present AND that the end-to-end cached
route/citation matches the golden record (which also covers the draft key via a naming CacheMiss).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.config import MODEL_LITE, MODEL_PRO  # noqa: E402
from agent.index import WerkzeugIndex  # noqa: E402
from agent.llm import CachedProvider, cache_key, default_cache_path  # noqa: E402
from agent.pipeline import answer_why, classify_prompt, draft_prompt, retrieve  # noqa: E402

_FIX = Path(__file__).resolve().parent / "fixtures"
_GOLDEN = json.loads((_FIX / "golden_questions.json").read_text(encoding="utf-8"))["questions"]
_CACHE = json.loads(default_cache_path().read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def index() -> WerkzeugIndex:
    return WerkzeugIndex.load()


@pytest.fixture(scope="module")
def cached() -> CachedProvider:
    return CachedProvider.from_file(default_cache_path())


@pytest.mark.parametrize("q", _GOLDEN, ids=lambda q: q["question"][:48])
def test_classify_key_present(q):
    """The classify (flash-lite) prompt of every golden question must be in the cache."""
    key = cache_key(MODEL_LITE, classify_prompt(q["question"]))
    assert key in _CACHE, f"classify cache miss for {q['question']!r} ({key})"


@pytest.mark.parametrize("q", _GOLDEN, ids=lambda q: q["question"][:48])
def test_draft_key_present(q, index):
    """The draft (pro) prompt of every golden question must be in the cache — explicit, not just
    implied by the end-to-end check (which skips draft for any 'unanswerable'-classified question)."""
    key = cache_key(MODEL_PRO, draft_prompt(q["question"], retrieve(q["question"], index)))
    assert key in _CACHE, f"draft cache miss for {q['question']!r} ({key})"


@pytest.mark.parametrize("q", _GOLDEN, ids=lambda q: q["question"][:48])
def test_route_and_citation_stable(q, index, cached):
    """End-to-end on the cached provider: route (+ citation for grounded) must match the golden record.

    answer_why raises CacheMiss naming the missing key if the draft (pro) cache key drifted, so this
    also covers the draft prompt — failing closed on any retrieval/cache drift.
    """
    a = answer_why(q["question"], index, cached)
    assert a.route == q["expected_route"], (
        f"route drift for {q['question']!r}: got {a.route!r}, expected {q['expected_route']!r}")
    if q["expected_route"] == "answer":
        assert a.citation == q["citation"], (
            f"citation drift for {q['question']!r}: got {a.citation!r}, expected {q['citation']!r}")
