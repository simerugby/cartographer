"""Hybrid provider logic — cache-first + budgeted live fallback. Deterministic (fake live, no Gemini)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.llm import BudgetExceeded, HybridProvider, LiveError, cache_key  # noqa: E402


class _FakeLive:
    def __init__(self, fail: bool = False):
        self.calls = 0
        self.fail = fail

    def generate(self, model: str, prompt: str) -> str:
        self.calls += 1
        if self.fail:
            raise LiveError("boom")
        return f"LIVE:{model}:{prompt[:8]}"


def test_cache_hit_never_touches_live():
    fake = _FakeLive()
    h = HybridProvider({cache_key("m", "p"): "CACHED"}, max_live_calls=5, live=fake)
    assert h.generate("m", "p") == "CACHED"
    assert fake.calls == 0


def test_miss_calls_live_then_caches_write_through():
    fake = _FakeLive()
    h = HybridProvider({}, max_live_calls=5, live=fake)
    r1 = h.generate("m", "q")
    assert r1.startswith("LIVE:") and fake.calls == 1
    r2 = h.generate("m", "q")  # served from the write-through cache now
    assert r2 == r1 and fake.calls == 1


def test_budget_exceeded_refuses():
    fake = _FakeLive()
    h = HybridProvider({}, max_live_calls=1, live=fake)
    h.generate("m", "a")
    with pytest.raises(BudgetExceeded):
        h.generate("m", "b")
    assert fake.calls == 1


def test_live_error_is_a_provider_error():
    h = HybridProvider({}, max_live_calls=5, live=_FakeLive(fail=True))
    with pytest.raises(LiveError):
        h.generate("m", "x")
